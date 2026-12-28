import json
import re
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from random import Random

from fhir_sense_bench.chart import Chart
from fhir_sense_bench.fhir import UCUM, Record, code_of, text_of
from fhir_sense_bench.planting.vocabulary import PREGNANCY, STRENGTHS

RESOURCE_TYPES = (
    "Patient",
    "Encounter",
    "Condition",
    "Observation",
    "MedicationRequest",
    "AllergyIntolerance",
)
TABLET = re.compile(r"\bTablet\b")
OUTSIDE_LINKS = ("Practitioner", "Organization", "Location", "PractitionerRole")
DATA_END = "2026-12-01"


def load_population(folder: Path) -> list[Chart]:
    by_patient: dict[str, list[Record]] = defaultdict(list)
    for resource_type in RESOURCE_TYPES:
        with (folder / f"{resource_type}.ndjson").open(encoding="utf-8") as lines:
            for line in lines:
                record = _add_tablet_unit(_drop_outside_links(json.loads(line)))
                by_patient[_patient_id(record)].append(record)
    return [Chart(records) for _, records in sorted(by_patient.items())]


def choose_patients(
    charts: list[Chart], size: int, per_group: int, max_results: int, rng: Random
) -> list[Chart]:
    """Pick patients at random, after reserving some who have the rarer facts the plan needs."""
    pool = [chart for chart in charts if len(chart.of("Observation")) <= max_results]
    rng.shuffle(pool)
    chosen: dict[str, Chart] = {}
    for belongs in GROUPS:
        for chart in [c for c in pool if belongs(c)][:per_group]:
            chosen.setdefault(chart.patient["id"], chart)
    for chart in pool:
        if len(chosen) >= size:
            break
        chosen.setdefault(chart.patient["id"], chart)
    return sorted(chosen.values(), key=lambda chart: chart.patient["id"])


def _has_food_allergy(chart: Chart) -> bool:
    return any("food" in a.get("category", []) for a in chart.of("AllergyIntolerance"))


def _is_deceased(chart: Chart) -> bool:
    return "deceasedDateTime" in chart.patient and bool(chart.of("MedicationRequest"))


def _was_pregnant(chart: Chart) -> bool:
    return any(code_of(c) == PREGNANCY[0] for c in chart.of("Condition"))


def _is_growing_teen(chart: Chart) -> bool:
    return sum(11 <= visit.age <= 15 for visit in chart.body_visits()) >= 2


def _is_heavy_adult(chart: Chart) -> bool:
    visits = [v for v in chart.body_visits() if v.age > 20 and v.bmi]
    return len(visits) >= 5 and visits[0].bmi["valueQuantity"]["value"] >= 28


def _is_young_child_with_labs(chart: Chart) -> bool:
    return chart.age_at(DATA_END) < 9 and _has_lab(chart, {"718-7", "2947-0", "2951-2"})


def _has_liver_tests(chart: Chart) -> bool:
    return _has_lab(chart, {"1742-6", "1920-8"})


def _has_adjustable_drug(chart: Chart) -> bool:
    return any(code_of(order) in STRENGTHS for order in chart.of("MedicationRequest"))


def _has_lab(chart: Chart, codes: set[str]) -> bool:
    return any(code_of(result) in codes for result in chart.of("Observation"))


GROUPS: tuple[Callable[[Chart], bool], ...] = (
    _has_food_allergy,
    _is_deceased,
    _was_pregnant,
    _is_growing_teen,
    _is_heavy_adult,
    _is_young_child_with_labs,
    _has_liver_tests,
    _has_adjustable_drug,
)


def _patient_id(record: Record) -> str:
    if record["resourceType"] == "Patient":
        return record["id"]
    link = record.get("subject") or record["patient"]
    return link["reference"].removeprefix("Patient/")


def _add_tablet_unit(record: Record) -> Record:
    """Synthea leaves dose units out. Without them, planted doses would be easy to spot."""
    if record["resourceType"] == "MedicationRequest" and TABLET.search(text_of(record)):
        for dosage in record.get("dosageInstruction", []):
            for dose in dosage.get("doseAndRate", []):
                if quantity := dose.get("doseQuantity"):
                    quantity.update(unit="{tbl}", system=UCUM, code="{tbl}")
    return record


def _drop_outside_links(value):
    """Keep only the display text of links to records that are not part of the data set."""
    if isinstance(value, dict):
        link = value.get("reference")
        if isinstance(link, str) and link.startswith(OUTSIDE_LINKS):
            value = {k: v for k, v in value.items() if k != "reference"}
        return {k: _drop_outside_links(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_drop_outside_links(item) for item in value]
    return value
