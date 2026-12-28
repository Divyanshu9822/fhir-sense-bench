import gzip
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, order=True)
class RawFinding:
    """What a tool said about one record, before it is matched with an error type."""

    record_id: str
    rule: str
    message: str


def write_findings(findings: Iterable[RawFinding], path: Path) -> int:
    unique = sorted(set(findings))
    lines = "".join(json.dumps(asdict(finding)) + "\n" for finding in unique)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(lines.encode(), mtime=0))
    return len(unique)


def read_findings(path: Path) -> list[RawFinding]:
    with gzip.open(path, "rt", encoding="utf-8") as lines:
        return [RawFinding(**json.loads(line)) for line in lines]
