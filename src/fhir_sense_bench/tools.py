import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import yaml

from fhir_sense_bench.findings import RawFinding
from fhir_sense_bench.scoring import Finding


@dataclass(frozen=True)
class Tool:
    name: str
    version: str
    url: str
    purpose: str
    command: str
    explains: dict[str, tuple[re.Pattern[str], ...]]

    def interpret(self, findings: Iterable[RawFinding]) -> Iterator[Finding]:
        """One finding can explain several error types, such as any date outside a lifetime."""
        for found in findings:
            matches = [
                error_type
                for error_type, patterns in self.explains.items()
                if any(pattern.search(found.rule) for pattern in patterns)
            ]
            for error_type in matches or [None]:
                yield Finding(found.record_id, found.rule, error_type)


def load_tool(path: Path) -> Tool:
    content = yaml.safe_load(path.read_text(encoding="utf-8"))
    explains = {
        error_type: tuple(re.compile(pattern) for pattern in patterns)
        for error_type, patterns in content.pop("explains").items()
    }
    return Tool(**content, explains=explains)
