from collections.abc import Collection
from random import Random

from fhir_sense_bench.chart import Chart, topic
from fhir_sense_bench.fhir import (
    LOINC,
    Record,
    category_of,
    code_of,
    concept,
    make_concept,
    set_concept,
    set_quantity,
    text_of,
    value_of,
)
from fhir_sense_bench.planting.registry import Change, Planter, error, trap
from fhir_sense_bench.planting.vocabulary import (
    LAB_SHORT_NAMES,
    SEVERE_RESULTS,
    TIGHTLY_CONTROLLED,
)

GLUCOSE_MG_PER_MMOL = 18.016
GLUCOSE_CODES = {"2345-7", "2339-0"}


@error("unit-missing")
def unit_missing(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng)
    if not lab:
        return None
    for name in ("unit", "code", "system"):
        lab["valueQuantity"].pop(name, None)
    return _change(lab, "unit removed")


@error("unit-wrong-kind")
def unit_wrong_kind(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, units={"mg/dL"}, name_part="[Mass/volume]")
    return lab and _relabel(lab, "mmol/L")


@error("unit-wrong-scale")
def unit_wrong_scale(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, units={"mg/dL", "g/dL"}, name_part="[Mass/volume]")
    return lab and _relabel(lab, "g/dL" if lab["valueQuantity"]["code"] == "mg/dL" else "mg/dL")


def _tenfold(factor: float) -> Planter:
    def plant(chart: Chart, rng: Random) -> Change | None:
        lab = pick_lab(chart, rng, codes=TIGHTLY_CONTROLLED, at_least=4)
        return lab and _set_value(lab, value_of(lab) * factor)

    return plant


error("lab-tenfold-high")(_tenfold(10))
error("lab-tenfold-low")(_tenfold(0.1))


@trap("severe-but-real-lab")
def severe_lab(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, codes=SEVERE_RESULTS)
    return lab and _set_value(lab, SEVERE_RESULTS[code_of(lab)])


@trap("acute-tenfold-rise")
def acute_rise(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, codes={"1742-6", "1920-8"})
    return lab and _set_value(lab, rng.choice([900, 1600, 2400]))


@trap("lab-short-name")
def lab_short_name(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, codes=LAB_SHORT_NAMES)
    if not lab:
        return None
    before = text_of(lab)
    concept(lab)["text"] = LAB_SHORT_NAMES[code_of(lab)]
    return Change((lab["id"],), f"text {before} became {text_of(lab)}")


@trap("glucose-by-moles")
def glucose_by_moles(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, codes=GLUCOSE_CODES)
    if not lab:
        return None
    before = value_of(lab)
    set_quantity(lab, before / GLUCOSE_MG_PER_MMOL, unit="mmol/L")
    set_concept(lab, make_concept(LOINC, "15074-8", "Glucose [Moles/volume] in Blood"))
    return Change((lab["id"],), f"glucose {before} mg/dL written as {value_of(lab)} mmol/L")


@trap("hemoglobin-per-litre")
def hemoglobin_per_litre(chart: Chart, rng: Random) -> Change | None:
    lab = pick_lab(chart, rng, codes={"718-7"})
    if not lab:
        return None
    before = value_of(lab)
    set_quantity(lab, before * 10, unit="g/L")
    return Change((lab["id"],), f"hemoglobin {before} g/dL written as {value_of(lab)} g/L")


@trap("unitless-test")
def unitless_test(chart: Chart, rng: Random) -> Change | None:
    model = pick_lab(chart, rng)
    if not model:
        return None
    inr = chart.add_copy(model, rng)
    name = "INR in Platelet poor plasma by Coagulation assay"
    set_concept(inr, make_concept(LOINC, "6301-6", name))
    set_quantity(inr, 1.1, unit="1")
    inr.pop("referenceRange", None)
    return Change((inr["id"],), "INR 1.1 added", copies={inr["id"]: model["id"]})


def pick_lab(
    chart: Chart,
    rng: Random,
    codes: Collection[str] | None = None,
    units: Collection[str] | None = None,
    name_part: str = "",
    at_least: int = 1,
) -> Record | None:
    choices = [
        lab
        for code, series in chart.series()
        if len(series) >= at_least and (codes is None or code in codes)
        for lab in series
        if category_of(lab) == "laboratory"
        and name_part in text_of(lab)
        and (units is None or lab["valueQuantity"].get("code") in units)
    ]
    if not choices:
        return None
    lab = rng.choice(choices)
    chart.claim(topic(lab))
    return lab


def _set_value(lab: Record, value: float) -> Change:
    before = value_of(lab)
    set_quantity(lab, value)
    return _change(lab, f"{before} became {value_of(lab)} {lab['valueQuantity'].get('unit')}")


def _relabel(lab: Record, unit: str) -> Change:
    before = lab["valueQuantity"]["unit"]
    set_quantity(lab, value_of(lab), unit=unit)
    return _change(lab, f"{value_of(lab)} {before} relabelled {unit}")


def _change(lab: Record, note: str) -> Change:
    return Change((lab["id"],), f"{text_of(lab)}: {note}")
