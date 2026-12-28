import json
import re
import subprocess
from collections import defaultdict
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fhir_sense_bench.dataset import read_records
from fhir_sense_bench.fhir import Record
from fhir_sense_bench.findings import RawFinding

US_CORE = "hl7.fhir.us.core#7.0.0"
PATIENTS_PER_BATCH = 20
PATIENT_PREFIX_LENGTH = 18
REPORTED = {"fatal", "error", "warning"}
ENTRY = re.compile(r"entry\[(\d+)\]")
CHANGING_PARTS = re.compile(
    r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|entry\[?\.?\d+\]?|'[^']*'|\d+"
)


def run(data: Path, work: Path, jar: Path, workers: int, heap: str) -> list[RawFinding]:
    """Validate in batches. Finished batches are kept, so a stopped run can continue."""
    bundles = _write_bundles(read_records(data), work / "bundles")
    batches = [
        bundles[start : start + PATIENTS_PER_BATCH]
        for start in range(0, len(bundles), PATIENTS_PER_BATCH)
    ]
    with ThreadPoolExecutor(workers) as pool:
        outputs = list(
            pool.map(
                lambda item: _validate(item[1], work / f"batch-{item[0]:02}", jar, heap),
                enumerate(batches),
            )
        )
    return [finding for output in outputs for finding in read_output(output)]


def read_output(path: Path) -> Iterator[RawFinding]:
    content = json.loads(path.read_text(encoding="utf-8"))
    outcomes = (
        [entry["resource"] for entry in content["entry"]]
        if content["resourceType"] == "Bundle"
        else [content]
    )
    for outcome in outcomes:
        entries = json.loads(_source_file(outcome).read_text(encoding="utf-8"))["entry"]
        for issue in outcome["issue"]:
            position = ENTRY.search(" ".join(issue.get("expression", [])))
            if issue["severity"] in REPORTED and position:
                message = issue["details"]["text"]
                yield RawFinding(
                    record_id=entries[int(position[1])]["resource"]["id"],
                    rule=f"{issue['severity']}: {CHANGING_PARTS.sub('#', message)}",
                    message=message,
                )


def _write_bundles(records: list[Record], folder: Path) -> list[Path]:
    """Synthea starts every id in a chart the same way, so one chart becomes one bundle."""
    charts: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        charts[record["id"][:PATIENT_PREFIX_LENGTH]].append(record)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, chart in sorted(charts.items()):
        entries = [
            {"fullUrl": f"http://bench.invalid/{r['resourceType']}/{r['id']}", "resource": r}
            for r in chart
        ]
        bundle = {"resourceType": "Bundle", "type": "collection", "entry": entries}
        path = (folder / f"{name}.json").resolve()
        path.write_text(json.dumps(bundle), encoding="utf-8")
        paths.append(path)
    return paths


def _validate(bundles: list[Path], folder: Path, jar: Path, heap: str) -> Path:
    output = folder / "output.json"
    if output.exists():
        return output
    folder.mkdir(parents=True, exist_ok=True)
    unfinished = folder / "unfinished.json"
    command = ["java", f"-Xmx{heap}", "-jar", str(jar), *map(str, bundles)]
    command += ["-version", "4.0.1", "-ig", US_CORE, "-output", str(unfinished)]
    with (folder / "log.txt").open("w") as log:
        # The validator exits with an error code whenever it finds a problem.
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    if not unfinished.exists():
        raise RuntimeError(f"The validator did not finish. See {folder / 'log.txt'}")
    return unfinished.rename(output)


def _source_file(outcome: Record) -> Path:
    return next(
        Path(extension["valueString"])
        for extension in outcome["extension"]
        if extension["url"].endswith("operationoutcome-file")
    )
