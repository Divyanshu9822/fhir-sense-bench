from random import Random

from fhir_sense_bench.chart import Chart, topic
from fhir_sense_bench.fhir import (
    LOINC,
    RXNORM,
    Record,
    category_of,
    concept,
    make_concept,
    set_concept,
    text_of,
    value_of,
)
from fhir_sense_bench.planting.registry import Change, error
from fhir_sense_bench.planting.vocabulary import COMMON_DRUGS, COMMON_LABS


@error("drug-code-text-mismatch")
def drug_mismatch(chart: Chart, rng: Random) -> Change | None:
    orders = chart.available("MedicationRequest")
    return _swap_name(chart, orders, RXNORM, COMMON_DRUGS, _first_word, rng)


@error("lab-code-text-mismatch")
def lab_mismatch(chart: Chart, rng: Random) -> Change | None:
    labs = [
        o
        for o in chart.available("Observation")
        if category_of(o) == "laboratory" and value_of(o) is not None
    ]
    return _swap_name(chart, labs, LOINC, COMMON_LABS, _first_word, rng)


@error("allergy-text-only")
def allergy_text_only(chart: Chart, rng: Random) -> Change | None:
    allergies = chart.available("AllergyIntolerance")
    if not allergies:
        return None
    allergy = rng.choice(allergies)
    chart.claim(topic(allergy))
    del allergy["code"]["coding"]
    return Change((allergy["id"],), f"{text_of(allergy)}: code removed")


def _swap_name(chart, records: list[Record], system, vocabulary, name_of, rng) -> Change | None:
    if not records:
        return None
    record = rng.choice(records)
    before = text_of(record)
    others = [
        (code, display)
        for code, display in sorted(vocabulary.items())
        if name_of(display) not in before.lower()
    ]
    code, display = rng.choice(others)
    chart.claim(topic(record))
    variant = rng.choice(["code-changed", "text-changed"])
    if variant == "text-changed":
        concept(record)["text"] = display
        note = f"code still means {before}, text now says {display}"
    else:
        set_concept(record, make_concept(system, code, display) | {"text": before})
        note = f"text still says {before}, code now means {display}"
    return Change((record["id"],), note, variant)


def _first_word(display: str) -> str:
    return display.split()[0].lower()
