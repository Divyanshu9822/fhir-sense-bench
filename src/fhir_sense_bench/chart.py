from collections.abc import Iterable, Iterator
from copy import deepcopy
from dataclasses import dataclass
from random import Random

from fhir_sense_bench.fhir import (
    BMI,
    HEIGHT,
    WEIGHT,
    Record,
    birth_date,
    code_of,
    moment,
    reference,
    set_quantity,
    value_of,
)

BODY_CODES = {WEIGHT: "weight", HEIGHT: "height", BMI: "bmi"}


@dataclass
class BodyVisit:
    age: float
    weight: Record
    height: Record
    bmi: Record | None = None

    @property
    def records(self) -> list[Record]:
        return [r for r in (self.weight, self.height, self.bmi) if r]

    def recalculate_bmi(self) -> None:
        if self.bmi:
            set_quantity(self.bmi, value_of(self.weight) / (value_of(self.height) / 100) ** 2)


class Chart:
    """One patient's records, with bookkeeping so that two changes never touch the same facts."""

    def __init__(self, records: Iterable[Record]):
        self.records = list(records)
        self.change_count = 0
        self._claimed: set[str] = set()
        self._changed_ids: set[str] = set()

    @property
    def patient(self) -> Record:
        return self.of("Patient")[0]

    def of(self, resource_type: str) -> list[Record]:
        return [r for r in self.records if r["resourceType"] == resource_type]

    def available(self, resource_type: str) -> list[Record]:
        return [
            r
            for r in self.of(resource_type)
            if topic(r) not in self._claimed and r["id"] not in self._changed_ids
        ]

    def record_change(self, record_ids: Iterable[str]) -> None:
        self.change_count += 1
        self._changed_ids.update(record_ids)

    def claim(self, *topics: str) -> None:
        self._claimed.update(topics)

    def is_claimed(self, name: str) -> bool:
        return name in self._claimed

    def is_untouched(self) -> bool:
        return not self._claimed

    def add_copy(self, original: Record, rng: Random) -> Record:
        copy = deepcopy(original)
        copy["id"] = new_id(original["id"], rng)
        self.records.append(copy)
        return copy

    def new_id(self, rng: Random) -> str:
        return new_id(self.patient["id"], rng)

    def age_at(self, timestamp: str) -> float:
        return (moment(timestamp).date() - birth_date(self.patient)).days / 365.25

    def _is_in_lifetime(self, result: Record) -> bool:
        """Synthea dates a few results outside the patient's life. Those are left alone."""
        taken = result["effectiveDateTime"]
        death = self.patient.get("deceasedDateTime")
        return self.age_at(taken) >= 0 and (death is None or moment(taken) <= moment(death))

    def body_visits(self) -> list[BodyVisit]:
        if self.is_claimed("body"):
            return []
        by_time: dict[str, dict[str, Record]] = {}
        for record in filter(self._is_in_lifetime, self.of("Observation")):
            if name := BODY_CODES.get(code_of(record)):
                by_time.setdefault(record["effectiveDateTime"], {})[name] = record
        return [
            BodyVisit(age=self.age_at(when), **found)
            for when, found in sorted(by_time.items())
            if {"weight", "height"} <= found.keys()
        ]

    def series(self) -> Iterator[tuple[str, list[Record]]]:
        by_code: dict[str, list[Record]] = {}
        for record in self.available("Observation"):
            if (
                value_of(record) is not None
                and code_of(record) not in BODY_CODES
                and self._is_in_lifetime(record)
            ):
                by_code.setdefault(code_of(record), []).append(record)
        yield from sorted(by_code.items())


def topic(record: Record) -> str:
    """Records that a checker would compare with each other share a topic."""
    kind = record["resourceType"]
    if kind == "Patient":
        return "patient"
    if kind == "Observation" and code_of(record) in BODY_CODES:
        return "body"
    if kind == "AllergyIntolerance":
        return reference(record)
    return f"{kind}:{code_of(record)}"


def new_id(original: str, rng: Random) -> str:
    """Keep the patient part of a Synthea id, so a planted record does not stand out."""
    return f"{original[:18]}-{rng.randrange(0x8000, 0xC000):04x}-{rng.randrange(16**12):012x}"
