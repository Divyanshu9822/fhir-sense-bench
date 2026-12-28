from datetime import timedelta
from random import Random

from fhir_sense_bench.chart import Chart, topic
from fhir_sense_bench.fhir import (
    SNOMED,
    Record,
    birth_sex,
    code_of,
    make_concept,
    moment,
    reference,
    set_concept,
    shift,
    text_of,
)
from fhir_sense_bench.planting.registry import Change, error, trap
from fhir_sense_bench.planting.vocabulary import (
    NO_KNOWN_ALLERGY,
    NO_KNOWN_DRUG_ALLERGY,
    PREGNANCY,
    PROSTATE_ENLARGEMENT,
)

SHORT_ILLNESSES = ("sinusitis", "pharyngitis", "bronchitis", "otitis", "sprain")
CATEGORIES = {
    "problem-list-item": {"code": "problem-list-item", "display": "Problem List Item"},
    "encounter-diagnosis": {"code": "encounter-diagnosis", "display": "Encounter Diagnosis"},
}
CONDITION_DATES = ("onsetDateTime", "abatementDateTime", "recordedDate")


@error("no-known-allergy-conflict")
def no_known_allergy(chart: Chart, rng: Random) -> Change | None:
    return _add_negative_allergy(chart, rng, chart.of("AllergyIntolerance"), NO_KNOWN_ALLERGY)


@trap("no-drug-allergy-with-food-allergy")
def no_known_drug_allergy(chart: Chart, rng: Random) -> Change | None:
    allergies = chart.of("AllergyIntolerance")
    if any("medication" in a.get("category", []) for a in allergies):
        return None
    food = [a for a in allergies if "food" in a.get("category", [])]
    return _add_negative_allergy(chart, rng, food, NO_KNOWN_DRUG_ALLERGY)


@error("sex-condition-conflict")
def sex_condition_conflict(chart: Chart, rng: Random) -> Change | None:
    conditions = chart.available("Condition")
    if not conditions or chart.is_claimed("patient") or chart.age_at(_latest(conditions)) < 18:
        return None
    impossible = PREGNANCY if birth_sex(chart.patient) == "M" else PROSTATE_ENLARGEMENT
    model = max(conditions, key=lambda c: c["recordedDate"])
    condition = chart.add_copy(model, rng)
    set_concept(condition, make_concept(SNOMED, *impossible))
    chart.claim(topic(condition), "patient")
    return Change(
        (condition["id"], chart.patient["id"]),
        f"{impossible[1]} added to a patient with birth sex {birth_sex(chart.patient)}",
        copies={condition["id"]: model["id"]},
    )


@trap("pregnancy-administrative-gender")
def pregnancy_with_male_gender(chart: Chart, rng: Random) -> Change | None:
    pregnancies = [c for c in chart.available("Condition") if code_of(c) == PREGNANCY[0]]
    if not pregnancies or chart.is_claimed("patient"):
        return None
    chart.patient["gender"] = "male"
    chart.claim("patient", topic(pregnancies[0]))
    ids = (chart.patient["id"], *(c["id"] for c in pregnancies))
    return Change(ids, "gender set to male, birth sex stays female")


@error("active-but-resolved")
def active_but_resolved(chart: Chart, rng: Random) -> Change | None:
    condition = _pick(chart, rng, lambda c: "abatementDateTime" in c)
    if not condition:
        return None
    condition["clinicalStatus"]["coding"][0]["code"] = "active"
    note = f"{text_of(condition)}: active, ended {condition['abatementDateTime'][:10]}"
    return Change((condition["id"],), note)


@error("duplicate-problem")
def duplicate_problem(chart: Chart, rng: Random) -> Change | None:
    return _repeat_at_later_visit(chart, rng, "problem-list-item", "on the problem list twice")


@trap("diagnosis-at-each-visit")
def diagnosis_at_each_visit(chart: Chart, rng: Random) -> Change | None:
    return _repeat_at_later_visit(chart, rng, "encounter-diagnosis", "diagnosed at two visits")


@trap("recurring-illness")
def recurring_illness(chart: Chart, rng: Random) -> Change | None:
    condition = _pick(
        chart,
        rng,
        lambda c: (
            "abatementDateTime" in c
            and any(name in text_of(c).lower() for name in SHORT_ILLNESSES)
            and chart.age_at(c["onsetDateTime"]) > 3
        ),
    )
    if not condition:
        return None
    earlier = chart.add_copy(condition, rng)
    earlier.pop("encounter", None)
    shift(earlier, CONDITION_DATES, timedelta(days=-rng.randrange(500, 900)))
    return Change(
        (condition["id"], earlier["id"]),
        f"{text_of(condition)}: earlier episode added in {earlier['onsetDateTime'][:4]}",
        copies={earlier["id"]: condition["id"]},
    )


def _repeat_at_later_visit(chart: Chart, rng: Random, category: str, note: str) -> Change | None:
    visits = chart.of("Encounter")
    condition = _pick(chart, rng, lambda c: _is_lasting_disease(c) and _later(visits, c))
    if not condition:
        return None
    visit = rng.choice(_later(visits, condition))
    copy = chart.add_copy(condition, rng)
    copy["encounter"] = {"reference": reference(visit)}
    copy["recordedDate"] = visit["period"]["start"]
    for record in (condition, copy):
        record["category"][0]["coding"][0].update(CATEGORIES[category])
    return Change(
        (condition["id"], copy["id"]),
        f"{text_of(condition)}: {note}, again on {copy['recordedDate'][:10]}",
        copies={copy["id"]: condition["id"]},
    )


def _add_negative_allergy(
    chart: Chart, rng: Random, allergies: list[Record], negative: tuple[str, str]
) -> Change | None:
    active = [a for a in allergies if topic(a) in {topic(b) for b in _free_allergies(chart)}]
    if not active or chart.is_claimed("allergy-list"):
        return None
    entry = chart.add_copy(active[0], rng)
    set_concept(entry, make_concept(SNOMED, *negative))
    for name in ("reaction", "category", "criticality"):
        entry.pop(name, None)
    chart.claim("allergy-list", *(topic(a) for a in chart.of("AllergyIntolerance")))
    return Change(
        (entry["id"], *(a["id"] for a in active)),
        f"{negative[1]} added beside {text_of(active[0])}",
        copies={entry["id"]: active[0]["id"]},
    )


def _free_allergies(chart: Chart) -> list[Record]:
    return [a for a in chart.available("AllergyIntolerance") if _is_active(a)]


def _pick(chart: Chart, rng: Random, suits) -> Record | None:
    choices = [c for c in chart.available("Condition") if suits(c)]
    if not choices:
        return None
    condition = rng.choice(choices)
    chart.claim(topic(condition))
    return condition


def _is_active(record: Record) -> bool:
    return record["clinicalStatus"]["coding"][0]["code"] == "active"


def _is_lasting_disease(condition: Record) -> bool:
    return _is_active(condition) and text_of(condition).endswith("(disorder)")


def _later(visits: list[Record], condition: Record) -> list[Record]:
    recorded = moment(condition["recordedDate"])
    return [v for v in visits if moment(v["period"]["start"]) > recorded + timedelta(days=30)]


def _latest(conditions: list[Record]) -> str:
    return max(c["recordedDate"] for c in conditions)
