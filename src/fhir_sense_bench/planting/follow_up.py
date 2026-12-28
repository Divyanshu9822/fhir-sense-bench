"""Mistakes added after the first round. They widen two problems seen on a vendor test system."""

from random import Random

from fhir_sense_bench.chart import Chart, topic
from fhir_sense_bench.fhir import Record, category_of, set_quantity, text_of, value_of
from fhir_sense_bench.planting.labs import pick_lab
from fhir_sense_bench.planting.registry import Change, PlannedChange
from fhir_sense_bench.planting.sealed import SEALED_PLAN

LONG_HISTORY = 4
WRONG_SCALE = {"mg/dL": "g/dL", "g/dL": "mg/dL"}
SAME_AMOUNT = {"mg/dL": ("mg/L", 10), "g/dL": ("g/L", 10)}


def wrong_throughout(chart: Chart, rng: Random) -> Change | None:
    series = _pick_history(chart, rng)
    if not series:
        return None
    before = series[0]["valueQuantity"]["code"]
    for lab in series:
        set_quantity(lab, value_of(lab), unit=WRONG_SCALE[before])
    return _change(series, f"{before} relabelled {WRONG_SCALE[before]}")


def other_unit_throughout(chart: Chart, rng: Random) -> Change | None:
    series = _pick_history(chart, rng)
    if not series:
        return None
    before = series[0]["valueQuantity"]["code"]
    unit, factor = SAME_AMOUNT[before]
    for lab in series:
        set_quantity(lab, value_of(lab) * factor, unit=unit)
    return _change(series, f"{before} converted to {unit}")


def mass_unit_on_moles(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, units={"mmol/L"}, name_part="[Moles/volume]")
    if not lab:
        return None
    unit = rng.choice(["mg/dL", "g/dL"])
    set_quantity(lab, value_of(lab), unit=unit)
    return Change((lab["id"],), f"{text_of(lab)}: mmol/L relabelled {unit}")


def milliequivalents(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, codes={"2951-2", "2947-0", "2823-3", "6298-4", "2075-0", "2069-3"})
    if not lab:
        return None
    set_quantity(lab, value_of(lab), unit="meq/L")
    return Change((lab["id"],), f"{text_of(lab)}: mmol/L written as meq/L")


def _pick_history(chart: Chart, rng: Random) -> list[Record] | None:
    """Every result of one test, when none of them has been changed already."""
    choices = [
        series
        for _, series in chart.series()
        if len(series) >= LONG_HISTORY
        and all(category_of(lab) == "laboratory" for lab in series)
        and "[Mass/volume]" in text_of(series[0])
        and len({lab["valueQuantity"]["code"] for lab in series}) == 1
        and series[0]["valueQuantity"]["code"] in WRONG_SCALE
    ]
    if not choices:
        return None
    series = rng.choice(choices)
    chart.claim(topic(series[0]))
    return series


def _change(series: list[Record], note: str) -> Change:
    name = text_of(series[0])
    return Change(tuple(lab["id"] for lab in series), f"{name}: all {len(series)} results, {note}")


FOLLOW_UP_PLAN = [
    *SEALED_PLAN,
    PlannedChange("unit-wrong-throughout", "error", wrong_throughout),
    PlannedChange("unit-wrong-throughout", "trap", other_unit_throughout),
    PlannedChange("mass-unit-on-moles-test", "error", mass_unit_on_moles),
    PlannedChange("mass-unit-on-moles-test", "trap", milliequivalents),
]
