import gzip
import json
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from fhir_sense_bench.build import PlantedChange
from fhir_sense_bench.chart import Chart
from fhir_sense_bench.fhir import Record
from fhir_sense_bench.scoring import AnswerKey, PlantedError, PlantedTrap

KEY_FILE = "answer-key.json"


def write_records(charts: list[Chart], folder: Path) -> int:
    """Write one compressed NDJSON file per resource type, as a FHIR bulk export would."""
    by_type: dict[str, list[Record]] = defaultdict(list)
    for chart in charts:
        for record in chart.records:
            by_type[record["resourceType"]].append(record)
    folder.mkdir(parents=True, exist_ok=True)
    for resource_type, records in by_type.items():
        records.sort(key=lambda record: record["id"])
        lines = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in records)
        path = folder / f"{resource_type}.ndjson.gz"
        path.write_bytes(gzip.compress(lines.encode(), mtime=0))
    return sum(len(records) for records in by_type.values())


def read_records(folder: Path) -> list[Record]:
    records = []
    for path in sorted(folder.glob("*.ndjson.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as lines:
            records += [json.loads(line) for line in lines]
    return records


def write_key(changes: list[PlantedChange], total_records: int, folder: Path) -> None:
    items = [
        {"kind": c.kind, "group": c.group, "patient": c.patient_id, **asdict(c.change)}
        for c in sorted(changes, key=lambda c: (c.group, c.kind))
    ]
    content = {"total_records": total_records, "changes": items}
    (folder / KEY_FILE).write_text(json.dumps(content, indent=1) + "\n", encoding="utf-8")


def read_key(folder: Path) -> AnswerKey:
    content = json.loads((folder / KEY_FILE).read_text(encoding="utf-8"))
    changes = content["changes"]
    return AnswerKey(
        errors=tuple(
            PlantedError(c["kind"], frozenset(c["record_ids"]))
            for c in changes
            if c["group"] == "error"
        ),
        traps=tuple(
            PlantedTrap(c["kind"], frozenset(c["record_ids"]))
            for c in changes
            if c["group"] == "trap"
        ),
        total_records=content["total_records"],
        copies={new: old for c in changes for new, old in c["copies"].items()},
        also_changed=frozenset(i for c in changes for i in c["also_changed"]),
    )
