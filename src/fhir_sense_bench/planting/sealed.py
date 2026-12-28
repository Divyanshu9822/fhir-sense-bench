"""Plants the sealed types by following the steps in spec/sealed/error_types.yaml."""

import itertools
from collections.abc import Callable
from datetime import datetime, timedelta
from random import Random

from fhir_sense_bench.chart import BodyVisit, Chart, topic
from fhir_sense_bench.fhir import (
    LOINC,
    RXNORM,
    SNOMED,
    UCUM,
    Record,
    category_of,
    code_of,
    make_concept,
    moment,
    reference,
    set_concept,
    set_quantity,
    shift,
    value_of,
)
from fhir_sense_bench.planting.identity_timing import DATA_END, RESULT_DATES
from fhir_sense_bench.planting.labs import pick_lab
from fhir_sense_bench.planting.registry import Change, PlannedChange, Planter

SEALED_PLAN: list[PlannedChange] = []

HOSPITAL = ("IMP", "EMER")
YEAR = timedelta(days=365)
NO_RESULT_YET = ("Result to follow", "Pending", "Awaiting result")

STROKE = ("230690007", "Cerebrovascular accident (disorder)")
PNEUMONIA = ("233604007", "Pneumonia (disorder)")
A_POSITIVE = ("278149003", "Blood group A Rh(D) positive (finding)")
O_POSITIVE = ("278147001", "Blood group O Rh(D) positive (finding)")
TRANSPLANT = ("23719005", "Transplantation of bone marrow (procedure)")
BLOOD_GROUP = ("882-1", "ABO and Rh group [Type] in Blood")
TOTAL_BILIRUBIN = ("1975-2", "Bilirubin.total [Mass/volume] in Serum or Plasma")
DIRECT_BILIRUBIN = ("1968-7", "Bilirubin.direct [Mass/volume] in Serum or Plasma")
AMOXICILLIN = ("308189", "amoxicillin 80 MG/ML Oral Suspension")
SYSTOLIC, DIASTOLIC = "8480-6", "8462-4"
TOTAL_CHOLESTEROL, HDL = "2093-3", "2085-9"
WEIGHT_PERCENTILES = {"77606-2", "59576-9"}
OTHER_HOSPITAL = "LAKESIDE COMMUNITY HOSPITAL"

AMOXICILLIN_MG_PER_KG, AMOXICILLIN_MG_PER_ML = 22.5, 80


def sealed(kind: str, group: str, share: float = 1) -> Callable[[Planter], Planter]:
    def register(planter: Planter) -> Planter:
        SEALED_PLAN.append(PlannedChange(kind, group, planter, share))
        return planter

    return register


def _empty_result(status: str) -> Planter:
    def plant(chart: Chart, rng: Random) -> Change | None:
        lab = pick_lab(chart, rng)
        if not lab:
            return None
        for field in ("valueQuantity", "interpretation", "referenceRange"):
            lab.pop(field, None)
        lab["valueString"], lab["status"] = rng.choice(NO_RESULT_YET), status
        if status == "registered":
            lab.pop("issued", None)
        return Change((lab["id"],), f"status {status}, value {lab['valueString']}")

    return plant


sealed("final-without-result", "error")(_empty_result("final"))
sealed("final-without-result", "trap")(_empty_result("registered"))


@sealed("old-stroke-coded-as-new", "error")
def old_stroke(chart: Chart, rng: Random) -> Change | None:
    in_hospital = _visits(chart, *HOSPITAL)

    def is_routine(visit: Record) -> bool:
        gaps = (abs(_start(visit) - _start(other)) for other in in_hospital)
        return all(gap > timedelta(days=60) for gap in gaps)

    routine = [visit for visit in _visits(chart, "AMB") if is_routine(visit)]
    return _two_strokes(chart, rng, in_hospital, routine, "coded again at an office visit")


@sealed("old-stroke-coded-as-new", "trap")
def second_stroke(chart: Chart, rng: Random) -> Change | None:
    in_hospital = _visits(chart, *HOSPITAL)
    return _two_strokes(chart, rng, in_hospital, in_hospital, "a second hospital stay")


def _two_strokes(
    chart: Chart, rng: Random, firsts: list[Record], seconds: list[Record], note: str
) -> Change | None:
    pairs = [
        (first, second)
        for first in firsts
        for second in seconds
        if _start(second) - _start(first) >= YEAR and chart.age_at(first["period"]["start"]) >= 40
    ]
    models = chart.of("Condition")
    known = any(code_of(condition) == STROKE[0] for condition in models)
    if not pairs or not models or known:
        return None
    first, second = rng.choice(pairs)
    old = _add_condition(chart, rng, STROKE, first, ends=_start(first) + timedelta(days=30))
    new = _add_condition(chart, rng, STROKE, second)
    return Change(
        (new["id"],),
        f"stroke on {old['onsetDateTime'][:10]}, {note} on {new['onsetDateTime'][:10]}",
        copies={old["id"]: models[0]["id"], new["id"]: models[0]["id"]},
        also_changed=(old["id"],),
    )


@sealed("teaspoons-for-millilitres", "error")
def teaspoons_for_millilitres(chart: Chart, rng: Random) -> Change | None:
    def right_volume(weight: float) -> float:
        return round(weight * AMOXICILLIN_MG_PER_KG / AMOXICILLIN_MG_PER_ML * 2) / 2

    return _add_liquid_order(chart, rng, (0, 100), right_volume)


@sealed("teaspoons-for-millilitres", "trap")
def right_teaspoon(chart: Chart, rng: Random) -> Change | None:
    return _add_liquid_order(chart, rng, (16, 20), lambda weight: 1)


def _add_liquid_order(
    chart: Chart, rng: Random, weights: tuple[float, float], dose_for: Callable[[float], float]
) -> Change | None:
    low, high = weights
    visits = [
        visit
        for visit in chart.body_visits()
        if 1 <= visit.age < 6 and low <= value_of(visit.weight) <= high
    ]
    models = chart.of("MedicationRequest")
    if not visits or not models:
        return None
    visit = rng.choice(visits)
    order = chart.add_copy(models[0], rng)
    for field in ("reasonReference", "reasonCode", "dispenseRequest", "note"):
        order.pop(field, None)
    set_concept(order, make_concept(RXNORM, *AMOXICILLIN))
    order["authoredOn"] = visit.weight["effectiveDateTime"]
    order["encounter"] = dict(visit.weight["encounter"])
    order["status"] = "completed"
    dose = dose_for(value_of(visit.weight))
    noun = "teaspoon" if dose == 1 else "teaspoons"
    quantity = {"value": dose, "unit": "teaspoon", "system": UCUM, "code": "[tsp_us]"}
    order["dosageInstruction"] = [
        {
            "text": f"Give {dose:g} {noun} twice a day",
            "timing": {"repeat": {"frequency": 2, "period": 1.0, "periodUnit": "d"}},
            "doseAndRate": [{"doseQuantity": quantity}],
        }
    ]
    chart.claim("body")
    return Change(
        (order["id"],),
        f"{dose:g} teaspoons of amoxicillin 80 mg/mL for {value_of(visit.weight)} kg",
        copies={order["id"]: models[0]["id"]},
    )


@sealed("blood-group-changed", "error")
def blood_group_changed(chart: Chart, rng: Random) -> Change | None:
    return _two_blood_groups(chart, rng, O_POSITIVE, timedelta(days=92))


@sealed("matching-blood-groups", "ordinary")
def matching_blood_groups(chart: Chart, rng: Random) -> Change | None:
    return _two_blood_groups(chart, rng, A_POSITIVE, timedelta(days=92))


@sealed("blood-group-changed", "trap")
def blood_group_after_transplant(chart: Chart, rng: Random) -> Change | None:
    change = _two_blood_groups(chart, rng, O_POSITIVE, YEAR)
    if not change:
        return None
    later = chart.records[-1]
    procedure = {
        "resourceType": "Procedure",
        "id": chart.new_id(rng),
        "status": "completed",
        "code": make_concept(SNOMED, *TRANSPLANT),
        "subject": dict(later["subject"]),
        "performedDateTime": (moment(later["effectiveDateTime"]) - timedelta(days=200)).isoformat(),
    }
    chart.records.append(procedure)
    return Change(
        change.record_ids,
        f"{change.note}, transplant {procedure['performedDateTime'][:10]}",
        copies=change.copies,
        also_changed=(procedure["id"],),
    )


def _two_blood_groups(
    chart: Chart, rng: Random, later_group: tuple[str, str], apart: timedelta
) -> Change | None:
    visits = _visits(chart)
    pairs = [(a, b) for a in visits for b in visits if _start(b) - _start(a) >= apart]
    model = _any_lab(chart)
    if not pairs or not model or chart.is_claimed("blood group"):
        return None
    chart.claim("blood group")
    added = []
    for visit, group in zip(rng.choice(pairs), (A_POSITIVE, later_group), strict=True):
        middle = _start(visit) + (_end(visit) - _start(visit)) / 2
        result = _add_lab(chart, rng, model, BLOOD_GROUP, middle, reference(visit))
        del result["valueQuantity"]
        result["valueCodeableConcept"] = make_concept(SNOMED, *group)
        added.append(result)
    days = [result["effectiveDateTime"][:10] for result in added]
    return Change(
        tuple(result["id"] for result in added),
        f"A positive on {days[0]}, {later_group[1][12]} positive on {days[1]}",
        copies={result["id"]: model["id"] for result in added},
    )


@sealed("child-weight-carried-forward", "error")
def weight_carried_forward(chart: Chart, rng: Random) -> Change | None:
    visits = [visit for visit in chart.body_visits() if visit.age < 3]
    runs = [
        run
        for run in _runs_of_four(visits)
        if run[-1].age - run[0].age >= 0.75
        and value_of(run[-1].weight) - value_of(run[0].weight) >= 1
    ]
    if not runs:
        return None
    run = rng.choice(runs)
    copied = value_of(run[0].weight)
    changed_times = {visit.weight["effectiveDateTime"] for visit in run[1:]}
    chart.records = [
        record
        for record in chart.records
        if not (
            code_of(record) in WEIGHT_PERCENTILES
            and record.get("effectiveDateTime") in changed_times
        )
    ]
    return _same_weight(chart, run, copied, f"{copied} kg copied to the next three visits")


@sealed("child-weight-carried-forward", "trap", share=0.5)
def steady_adult_weight(chart: Chart, rng: Random) -> Change | None:
    def is_steady(run: list[BodyVisit]) -> bool:
        weights = [value_of(visit.weight) for visit in run]
        gaps = [later.age - earlier.age for earlier, later in itertools.pairwise(run)]
        return max(weights) - min(weights) <= 2 and all(0.8 <= gap <= 1.3 for gap in gaps)

    visits = [visit for visit in chart.body_visits() if visit.age >= 20]
    runs = [run for run in _runs_of_four(visits) if is_steady(run)]
    if not runs:
        return None
    run = rng.choice(runs)
    weight = round(value_of(run[0].weight))
    return _same_weight(chart, run, weight, f"{weight} kg at four yearly visits")


@sealed("child-weight-carried-forward", "trap", share=0.5)
def child_weighed_twice(chart: Chart, rng: Random) -> Change | None:
    visits = [visit for visit in chart.body_visits() if visit.age < 3]
    encounters = {reference(visit): visit for visit in chart.of("Encounter")}
    if not visits:
        return None
    weight = rng.choice(visits).weight
    encounter = encounters[weight["encounter"]["reference"]]
    later = timedelta(days=3)
    follow_up = _add_stay(chart, rng, encounter, _start(encounter) + later, _end(encounter) + later)
    again = chart.add_copy(weight, rng)
    shift(again, RESULT_DATES, later)
    again["encounter"] = {"reference": reference(follow_up)}
    chart.claim("body")
    return Change(
        (weight["id"], again["id"]),
        f"{value_of(weight)} kg again three days later",
        copies={again["id"]: weight["id"], follow_up["id"]: encounter["id"]},
        also_changed=(follow_up["id"],),
    )


def _runs_of_four(visits: list[BodyVisit]) -> list[list[BodyVisit]]:
    return [visits[start : start + 4] for start in range(len(visits) - 3)]


def _same_weight(chart: Chart, run: list[BodyVisit], weight: float, note: str) -> Change:
    for visit in run:
        set_quantity(visit.weight, weight)
        visit.recalculate_bmi()
    chart.claim("body")
    return Change(
        tuple(visit.weight["id"] for visit in run),
        note,
        also_changed=tuple(visit.bmi["id"] for visit in run if visit.bmi),
    )


@sealed("diastolic-above-systolic", "error")
def diastolic_above_systolic(chart: Chart, rng: Random) -> Change | None:
    picked = _pick_blood_pressure(chart, rng)
    if not picked:
        return None
    record, upper, lower = picked
    upper["value"], lower["value"] = lower["value"], upper["value"]
    record.pop("interpretation", None)
    return Change((record["id"],), f"systolic {upper['value']}, diastolic {lower['value']}")


@sealed("diastolic-above-systolic", "trap")
def diastolic_listed_first(chart: Chart, rng: Random) -> Change | None:
    picked = _pick_blood_pressure(chart, rng)
    if not picked:
        return None
    record = picked[0]
    record["component"].sort(key=lambda part: code_of(part | {"resourceType": ""}) != DIASTOLIC)
    return Change((record["id"],), "diastolic listed first")


def _pick_blood_pressure(chart: Chart, rng: Random) -> tuple[Record, Record, Record] | None:
    options = []
    for record in chart.available("Observation"):
        parts = {
            part["code"]["coding"][0]["code"]: part.get("valueQuantity")
            for part in record.get("component", [])
        }
        upper, lower = parts.get(SYSTOLIC), parts.get(DIASTOLIC)
        if upper and lower and upper["value"] - lower["value"] >= 20:
            options.append((record, upper, lower))
    if not options:
        return None
    picked = rng.choice(options)
    chart.claim(topic(picked[0]))
    return picked


@sealed("part-larger-than-total", "error", share=0.5)
def hdl_above_total(chart: Chart, rng: Random) -> Change | None:
    series = dict(chart.series())
    parts = {lab["effectiveDateTime"]: lab for lab in series.get(HDL, [])}
    pairs = [
        (total, parts[total["effectiveDateTime"]])
        for total in series.get(TOTAL_CHOLESTEROL, [])
        if 120 <= value_of(total) <= 170 and total["effectiveDateTime"] in parts
    ]
    if not pairs:
        return None
    total, part = rng.choice(pairs)
    set_quantity(part, value_of(total) + rng.uniform(10, 20))
    chart.claim(topic(total), topic(part))
    return Change(
        (total["id"], part["id"]),
        f"total cholesterol {value_of(total)}, HDL {value_of(part)}",
        "cholesterol",
    )


@sealed("part-larger-than-total", "error", share=0.5)
def direct_above_total(chart: Chart, rng: Random) -> Change | None:
    return _add_bilirubin(chart, rng, [(0.8, 1.3)])


@sealed("normal-bilirubin", "ordinary", share=0.5)
def normal_bilirubin(chart: Chart, rng: Random) -> Change | None:
    return _add_bilirubin(chart, rng, [(0.8, 0.2)])


@sealed("part-larger-than-total", "trap")
def bilirubin_on_two_days(chart: Chart, rng: Random) -> Change | None:
    return _add_bilirubin(chart, rng, [(3.6, 2.4), (0.9, 0.2)])


def _add_bilirubin(chart: Chart, rng: Random, pairs: list[tuple[float, float]]) -> Change | None:
    labs = [lab for _, series in chart.series() for lab in series if _is_lab(lab)]
    if any(code_of(result) == TOTAL_BILIRUBIN[0] for result in chart.of("Observation")):
        return None
    models = [rng.choice(labs)] if labs else []
    if models and len(pairs) == 2:
        earliest = moment(models[0]["effectiveDateTime"]) + timedelta(days=60)
        models += [lab for lab in labs if moment(lab["effectiveDateTime"]) >= earliest][:1]
    if len(models) < len(pairs):
        return None
    added, copies = [], {}
    for model, values in zip(models, pairs, strict=True):
        for name, value in zip((TOTAL_BILIRUBIN, DIRECT_BILIRUBIN), values, strict=True):
            when, visit = moment(model["effectiveDateTime"]), model["encounter"]["reference"]
            result = _add_lab(chart, rng, model, name, when, visit)
            result["effectiveDateTime"] = model["effectiveDateTime"]
            set_quantity(result, value, unit="mg/dL")
            added.append(result["id"])
            copies[result["id"]] = model["id"]
    note = "; ".join(f"total {total}, direct {direct}" for total, direct in pairs)
    return Change(tuple(added), f"bilirubin {note}", "bilirubin", copies=copies)


@sealed("overlapping-hospital-stays", "error")
def overlapping_stays(chart: Chart, rng: Random) -> Change | None:
    apart = timedelta(days=3)
    picked = _pick_stay(chart, rng, room=timedelta(days=6) + apart)
    if not picked:
        return None
    end = max(_end(picked), _start(picked) + timedelta(days=6))
    _set_period(picked, _start(picked), end)
    other = _add_stay(chart, rng, picked, _start(picked) + apart, end + apart)
    return _second_hospital(chart, rng, picked, other)


@sealed("overlapping-hospital-stays", "trap")
def transfer(chart: Chart, rng: Random) -> Change | None:
    picked = _pick_stay(chart, rng, room=timedelta(days=12))
    if not picked:
        return None
    end = max(_end(picked), _start(picked) + timedelta(days=6)).replace(hour=14)
    _set_period(picked, _start(picked), end)
    arrival = end + timedelta(hours=1, minutes=30)
    other = _add_stay(chart, rng, picked, arrival, arrival + timedelta(days=4))
    picked["hospitalization"] = {
        "dischargeDisposition": _coded("discharge-disposition", "other-hcf")
    }
    other["hospitalization"] = {"admitSource": _coded("admit-source", "hosp-trans")}
    return _second_hospital(chart, rng, picked, other)


def _pick_stay(chart: Chart, rng: Random, room: timedelta) -> Record | None:
    """A stay that can be made longer without running into the next visit."""
    visits = _visits(chart)

    def has_room(stay: Record) -> bool:
        needed = max(_end(stay), _start(stay)) + room
        clear = all(_start(v) <= _start(stay) or _start(v) > needed for v in visits)
        return clear and needed <= _last_moment(chart)

    stays = [stay for stay in _visits(chart, "IMP") if has_room(stay)]
    if not stays or not chart.of("Condition") or chart.is_claimed("stays"):
        return None
    chart.claim("stays")
    return rng.choice(stays)


def _second_hospital(chart: Chart, rng: Random, first: Record, second: Record) -> Change:
    second["serviceProvider"] = {"display": OTHER_HOSPITAL}
    second["location"] = [{"location": {"display": OTHER_HOSPITAL}}]
    second["reasonCode"] = [make_concept(SNOMED, *PNEUMONIA)]
    model = chart.of("Condition")[0]
    condition = _add_condition(chart, rng, PNEUMONIA, second, ends=_end(second))
    return Change(
        (first["id"], second["id"]),
        " and ".join(
            f"{stay['period']['start'][:16]} to {stay['period']['end'][:16]}"
            for stay in (first, second)
        ),
        copies={second["id"]: first["id"], condition["id"]: model["id"]},
        also_changed=(condition["id"],),
    )


def _coded(system: str, code: str) -> Record:
    return {"coding": [{"system": f"http://terminology.hl7.org/CodeSystem/{system}", "code": code}]}


def _visits(chart: Chart, *classes: str) -> list[Record]:
    visits = [
        visit
        for visit in chart.available("Encounter")
        if (not classes or visit["class"]["code"] in classes) and _end(visit) <= _last_moment(chart)
    ]
    return sorted(visits, key=_start)


def _last_moment(chart: Chart) -> datetime:
    return moment(chart.patient.get("deceasedDateTime", f"{DATA_END}T00:00:00-05:00"))


def _start(visit: Record) -> datetime:
    return moment(visit["period"]["start"])


def _end(visit: Record) -> datetime:
    return moment(visit["period"]["end"])


def _set_period(visit: Record, start: datetime, end: datetime) -> None:
    period = {"start": start.isoformat(), "end": end.isoformat()}
    visit["period"] = period
    for participant in visit.get("participant", []):
        participant["period"] = dict(period)


def _add_stay(chart: Chart, rng: Random, like: Record, start: datetime, end: datetime) -> Record:
    stay = chart.add_copy(like, rng)
    for identifier in stay.get("identifier", []):
        identifier["value"] = stay["id"]
    _set_period(stay, start, end)
    return stay


def _add_condition(
    chart: Chart, rng: Random, name: tuple[str, str], visit: Record, ends: datetime | None = None
) -> Record:
    condition = chart.add_copy(chart.of("Condition")[0], rng)
    set_concept(condition, make_concept(SNOMED, *name))
    condition["encounter"] = {"reference": reference(visit)}
    condition["onsetDateTime"] = condition["recordedDate"] = visit["period"]["start"]
    condition.pop("abatementDateTime", None)
    if ends:
        condition["abatementDateTime"] = ends.isoformat()
    condition["clinicalStatus"]["coding"][0]["code"] = "resolved" if ends else "active"
    condition["verificationStatus"]["coding"][0]["code"] = "confirmed"
    return condition


def _is_lab(record: Record) -> bool:
    return category_of(record) == "laboratory" and "encounter" in record


def _any_lab(chart: Chart) -> Record | None:
    return next((lab for _, series in chart.series() for lab in series if _is_lab(lab)), None)


def _add_lab(
    chart: Chart, rng: Random, model: Record, name: tuple[str, str], when: datetime, visit: str
) -> Record:
    result = chart.add_copy(model, rng)
    for field in ("referenceRange", "interpretation", "note"):
        result.pop(field, None)
    set_concept(result, make_concept(LOINC, *name))
    result["encounter"] = {"reference": visit}
    result["effectiveDateTime"] = when.isoformat()
    result["issued"] = when.isoformat(timespec="milliseconds")
    return result
