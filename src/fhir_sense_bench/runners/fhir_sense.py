import json
import subprocess
from collections.abc import Iterator
from pathlib import Path

from fhir_sense_bench.findings import RawFinding
from fhir_sense_bench.population import DATA_END

INCOMPLETE = 2


def run(data: Path, work: Path, program: Path) -> list[RawFinding]:
    work.mkdir(parents=True, exist_ok=True)
    report = work / "report.json"
    command = [str(program), "check", str(data), "--json", str(report)]
    command += ["--as-of", DATA_END, "--audit-log", str(work / "audit.jsonl")]
    with (work / "log.txt").open("w") as log:
        exit_code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
    if exit_code == INCOMPLETE:
        raise RuntimeError(f"fhir-sense did not finish. See {work / 'log.txt'}")
    return list(read_output(report))


def read_output(report: Path) -> Iterator[RawFinding]:
    for finding in json.loads(report.read_text(encoding="utf-8"))["findings"]:
        for name in finding["records"]:
            yield RawFinding(name.split("/", 1)[1], finding["rule"], finding["message"])
