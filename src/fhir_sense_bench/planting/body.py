from random import Random

from fhir_sense_bench.chart import BodyVisit, Chart
from fhir_sense_bench.fhir import set_quantity, value_of
from fhir_sense_bench.planting.registry import Change, error, trap

POUNDS_PER_KG = 2.20462


@error("pounds-as-kilograms")
def pounds_as_kilograms(chart: Chart, rng: Random) -> Change | None:
    visit = _pick(chart, rng, at_least=3)
    if not visit:
        return None
    before = value_of(visit.weight)
    set_quantity(visit.weight, before * POUNDS_PER_KG)
    return _finish(chart, visit, rng, f"weight {before} kg became {value_of(visit.weight)} kg")


@error("weight-digit-error")
def weight_digit_error(chart: Chart, rng: Random) -> Change | None:
    visit = _pick(chart, rng, at_least=3, min_age=20)
    if not visit:
        return None
    before = value_of(visit.weight)
    set_quantity(visit.weight, before * rng.choice([10, 0.1]))
    return _finish(chart, visit, rng, f"weight {before} kg became {value_of(visit.weight)} kg")


@error("adult-height-jump")
def adult_height_jump(chart: Chart, rng: Random) -> Change | None:
    visit = _pick(chart, rng, at_least=3, min_age=20)
    if not visit:
        return None
    before = value_of(visit.height)
    set_quantity(visit.height, before + rng.choice([-30, 30]))
    return _finish(chart, visit, rng, f"height {before} cm became {value_of(visit.height)} cm")


@error("height-weight-swapped")
def height_weight_swapped(chart: Chart, rng: Random) -> Change | None:
    visit = _pick(chart, rng, at_least=3, min_age=20)
    if not visit:
        return None
    weight, height = value_of(visit.weight), value_of(visit.height)
    set_quantity(visit.weight, height)
    set_quantity(visit.height, weight)
    return _finish(chart, visit, rng, f"height {height} cm and weight {weight} kg swapped")


@error("bmi-mismatch")
def bmi_mismatch(chart: Chart, rng: Random) -> Change | None:
    visit = _pick(chart, rng, at_least=1, needs_bmi=True)
    if not visit:
        return None
    before = value_of(visit.bmi)
    set_quantity(visit.bmi, before * 1.45 if before < 25 else before / 1.45)
    chart.claim("body")
    return Change(_ids([visit]), f"BMI {before} became {value_of(visit.bmi)}")


@trap("weight-in-pounds")
def weight_in_pounds(chart: Chart, rng: Random) -> Change | None:
    visit = _pick(chart, rng, at_least=3)
    if not visit:
        return None
    before = value_of(visit.weight)
    set_quantity(visit.weight, before * POUNDS_PER_KG, unit="[lb_av]")
    chart.claim("body")
    return Change(_ids([visit]), f"weight {before} kg written as {value_of(visit.weight)} lb")


@trap("rounded-bmi")
def rounded_bmi(chart: Chart, rng: Random) -> Change | None:
    visit = _pick(chart, rng, at_least=1, needs_bmi=True)
    if not visit:
        return None
    before = value_of(visit.bmi)
    set_quantity(visit.bmi, round(before))
    chart.claim("body")
    return Change(_ids([visit]), f"BMI {before} rounded to {value_of(visit.bmi)}")


@trap("large-real-weight-loss")
def large_weight_loss(chart: Chart, rng: Random) -> Change | None:
    visits = [v for v in chart.body_visits() if v.age > 20 and v.bmi]
    losing = visits[-4:]
    if len(visits) < 5 or value_of(visits[0].bmi) < 28 or losing[-1].age - losing[0].age < 2:
        return None
    before = value_of(losing[-1].weight)
    for visit, share in zip(losing, (0.92, 0.83, 0.75, 0.68), strict=True):
        set_quantity(visit.weight, value_of(visit.weight) * share)
        visit.recalculate_bmi()
    chart.claim("body")
    return Change(_ids(losing), f"last weight {before} kg became {value_of(losing[-1].weight)} kg")


@trap("growth-spurt")
def growth_spurt(chart: Chart, rng: Random) -> Change | None:
    visits = chart.body_visits()
    starts = [
        i
        for i in range(1, len(visits))
        if 11 <= visits[i].age <= 15 and visits[i].age - visits[i - 1].age <= 1.5
    ]
    if not starts:
        return None
    taller = visits[starts[0] :]
    for visit in taller:
        set_quantity(visit.height, value_of(visit.height) + 6)
        visit.recalculate_bmi()
    chart.claim("body")
    return Change(_ids(taller), f"6 cm added from age {taller[0].age:.0f} onward")


def _pick(
    chart: Chart, rng: Random, at_least: int, min_age: float = 0, needs_bmi: bool = False
) -> BodyVisit | None:
    visits = [v for v in chart.body_visits() if v.age >= min_age and (v.bmi or not needs_bmi)]
    return rng.choice(visits) if len(visits) >= at_least else None


def _finish(chart: Chart, visit: BodyVisit, rng: Random, note: str) -> Change:
    """Some systems keep the old BMI, others recalculate it from the wrong value."""
    variant = rng.choice(["bmi-kept", "bmi-recalculated"]) if visit.bmi else "no-bmi"
    if variant == "bmi-recalculated":
        visit.recalculate_bmi()
    chart.claim("body")
    return Change(_ids([visit]), note, variant)


def _ids(visits: list[BodyVisit]) -> tuple[str, ...]:
    return tuple(record["id"] for visit in visits for record in visit.records)
