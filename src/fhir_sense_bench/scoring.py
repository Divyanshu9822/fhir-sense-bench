from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from math import sqrt

Z_95 = 1.959964


@dataclass(frozen=True)
class Finding:
    record_id: str
    rule: str
    error_type: str | None = None


@dataclass(frozen=True)
class PlantedError:
    error_type: str
    record_ids: frozenset[str]


@dataclass(frozen=True)
class PlantedTrap:
    trap: str
    record_ids: frozenset[str]


@dataclass(frozen=True)
class AnswerKey:
    errors: tuple[PlantedError, ...]
    traps: tuple[PlantedTrap, ...]
    total_records: int
    copies: Mapping[str, str] = field(default_factory=dict)
    also_changed: frozenset[str] = frozenset()

    @property
    def changed_records(self) -> frozenset[str]:
        planted = (item.record_ids for item in (*self.errors, *self.traps))
        return self.also_changed.union(*planted)


@dataclass(frozen=True)
class Rate:
    count: int
    total: int

    @property
    def value(self) -> float:
        return self.count / self.total if self.total else 0.0

    @property
    def interval(self) -> tuple[float, float]:
        """Wilson 95% range, which stays sensible for small counts."""
        if not self.total:
            return 0.0, 1.0
        n, p, z2 = self.total, self.value, Z_95**2
        centre = (p + z2 / (2 * n)) / (1 + z2 / n)
        margin = Z_95 * sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
        return max(0.0, centre - margin), min(1.0, centre + margin)


@dataclass(frozen=True)
class Score:
    flagged: dict[str, Rate]
    explained: dict[str, Rate]
    traps: dict[str, Rate]
    untouched_records: Rate = field(default_factory=lambda: Rate(0, 0))


def score(key: AnswerKey, planted: Iterable[Finding], clean: Iterable[Finding]) -> Score:
    new_findings = _new_findings(planted, clean, key.copies)
    flagged = new_findings.keys()

    def explains(error: PlantedError) -> bool:
        return any(
            finding.error_type == error.error_type
            for record_id in error.record_ids
            for finding in new_findings.get(record_id, ())
        )

    return Score(
        flagged=_rates((e.error_type, not e.record_ids.isdisjoint(flagged)) for e in key.errors),
        explained=_rates((e.error_type, explains(e)) for e in key.errors),
        traps=_rates((t.trap, not t.record_ids.isdisjoint(flagged)) for t in key.traps),
        untouched_records=Rate(
            len(flagged - key.changed_records), key.total_records - len(key.changed_records)
        ),
    )


def _new_findings(
    planted: Iterable[Finding], clean: Iterable[Finding], copies: Mapping[str, str]
) -> dict[str, list[Finding]]:
    """A copied record is compared with its original, so routine complaints earn no credit."""
    already_reported = {(finding.record_id, finding.rule) for finding in clean}
    new = defaultdict(list)
    for finding in planted:
        original = copies.get(finding.record_id, finding.record_id)
        if (original, finding.rule) not in already_reported:
            new[finding.record_id].append(finding)
    return dict(new)


def _rates(outcomes: Iterable[tuple[str, bool]]) -> dict[str, Rate]:
    hits, totals = Counter(), Counter()
    for name, hit in outcomes:
        totals[name] += 1
        hits[name] += hit
    return {name: Rate(hits[name], total) for name, total in totals.items()}
