from collections.abc import Iterator
from dataclasses import dataclass
from random import Random

from fhir_sense_bench.chart import Chart
from fhir_sense_bench.planting import ERRORS, TRAPS, Change, Planter

# These need a chart nobody else has changed, or facts that few patients have.
FIRST = (
    "duplicate-patient",
    "large-real-weight-loss",
    "growth-spurt",
    "no-drug-allergy-with-food-allergy",
    "no-known-allergy-conflict",
    "allergy-text-only",
    "pregnancy-administrative-gender",
    "strength-change",
    "drug-abbreviation",
    "drug-active-and-stopped",
    "planned-order",
    "order-after-death",
    "prenatal-record",
    "acute-tenfold-rise",
)


class NotEnoughPatients(RuntimeError):
    pass


@dataclass(frozen=True)
class PlannedChange:
    kind: str
    group: str
    planter: Planter


@dataclass(frozen=True)
class PlantedChange:
    kind: str
    group: str
    patient_id: str
    change: Change


def plant_all(charts: list[Chart], per_type: int, rng: Random) -> list[PlantedChange]:
    return [planted for planned in _plan() for planted in _plant(planned, charts, per_type, rng)]


def _plan() -> list[PlannedChange]:
    planned = [
        *(PlannedChange(kind, "error", planter) for kind, planter in ERRORS.items()),
        *(PlannedChange(kind, "trap", planter) for kind, planter in TRAPS.items()),
    ]
    order = {kind: position for position, kind in enumerate(FIRST)}
    return sorted(planned, key=lambda item: order.get(item.kind, len(FIRST)))


def _plant(
    planned: PlannedChange, charts: list[Chart], count: int, rng: Random
) -> Iterator[PlantedChange]:
    done = 0
    for chart in _least_changed_first(charts, rng):
        if done == count:
            return
        change = planned.planter(chart, rng)
        if change:
            chart.record_change(change.record_ids)
            done += 1
            yield PlantedChange(planned.kind, planned.group, chart.patient["id"], change)
    if done < count:
        raise NotEnoughPatients(f"{planned.kind}: placed {done} of {count}")


def _least_changed_first(charts: list[Chart], rng: Random) -> list[Chart]:
    shuffled = rng.sample(charts, len(charts))
    return sorted(shuffled, key=lambda chart: chart.change_count)
