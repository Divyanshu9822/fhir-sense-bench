"""Plants the second sealed set by following the steps in spec/sealed-2/error_types.yaml."""

import itertools
import re
from collections.abc import Callable
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta
from random import Random

from fhir_sense_bench.chart import Chart, new_id
from fhir_sense_bench.fhir import (
    LOINC,
    RXNORM,
    SNOMED,
    UCUM,
    Record,
    birth_date,
    birth_sex,
    category_of,
    code_of,
    concept,
    make_concept,
    moment,
    reference,
    set_concept,
    set_quantity,
    text_of,
    value_of,
)
from fhir_sense_bench.planting.identity_timing import DATA_END
from fhir_sense_bench.planting.registry import Change, PlannedChange, Planter

HYPERTENSION = ("59621000", "Essential hypertension")
ANXIETY = ("197480006", "Anxiety disorder")
ARTHRITIS = ("69896004", "Rheumatoid arthritis")
TYPE_1 = ("46635009", "Type 1 diabetes mellitus")
TYPE_2 = ("44054006", "Type 2 diabetes mellitus")
HYDROXYZINE = ("995258", "hydroxyzine hydrochloride 25 MG Oral Tablet")
HYDRALAZINE = ("905225", "hydralazine hydrochloride 25 MG Oral Tablet")
METHOTREXATE = ("105585", "methotrexate 2.5 MG Oral Tablet")
METFORMIN = ("861007", "metformin hydrochloride 500 MG Oral Tablet")
PENICILLIN = ("91936005", "Allergy to penicillin")
SULFONAMIDE = ("91939003", "Allergy to sulfonamide")
TOLERANCE_TEST = ("113076002", "Glucose tolerance test")
ALLERGY_TEST = ("252569009", "Test for allergens")
NEGATIVE = ("260385009", "Negative")
NEVER_SMOKED = ("266919005", "Never smoked tobacco")
EX_SMOKER = ("8517006", "Ex-smoker")
DAILY_SMOKER = ("449868002", "Smokes tobacco daily")
FASTING = ("1558-6", "Fasting glucose [Mass/volume] in Serum or Plasma")
AFTER_DRINK = (
    "1518-0",
    "Glucose [Mass/volume] in Serum or Plasma --2 hours post 75 g glucose PO",
)
SERUM_POTASSIUM = ("2823-3", "Potassium [Moles/volume] in Serum or Plasma")
POTASSIUM = {"2823-3", "6298-4"}
SMOKING_STATUS = "72166-2"

ITCH_OR_ANXIETY = re.compile(r"anxi|itch|prurit|hives|urticaria|eczema|dermatitis|allerg", re.I)
CANCER = re.compile(r"cancer|neoplasm|carcinoma|malignan|tumou?r|leukemia|lymphoma", re.I)
PREGNANCY = re.compile(r"pregnan", re.I)
DIABETES = re.compile(r"diabet", re.I)
SMOKING = re.compile(r"smok|tobacco", re.I)
ASTHMA = re.compile(r"asthma", re.I)
PENICILLINS = re.compile(r"cillin", re.I)

DAY = timedelta(days=1)
OUTPATIENT = "AMB"
STATUS = "http://terminology.hl7.org/CodeSystem/condition-clinical"
VERIFICATION = "http://terminology.hl7.org/CodeSystem/condition-ver-status"
ALLERGY_STATUS = "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical"
ALLERGY_VERIFICATION = "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification"


def second_sealed_plan(charts: list[Chart]) -> list[PlannedChange]:
    """Rare patients come first, because nobody gets two changes."""
    models = _Models(charts)

    def planned(
        kind: str, group: str, plant: Callable[..., Change | None], *options
    ) -> PlannedChange:
        def planter(chart: Chart, rng: Random) -> Change | None:
            models.copies = {}
            change = plant(models, chart, rng, *options)
            return change and replace(change, copies=models.copies)

        return PlannedChange(kind, group, _once(planter))

    return [
        planned("two-diabetes-types", "error", _two_diabetes_types, False),
        planned("two-diabetes-types", "trap", _two_diabetes_types, True),
        planned("look-alike-drug-wrong-reason", "error", _order_for_pressure, HYDROXYZINE),
        planned("right-drug-for-pressure", "ordinary", _order_for_pressure, HYDRALAZINE),
        planned("look-alike-drug-wrong-reason", "trap", _order_for_anxiety),
        planned("result-in-wrong-chart", "error", _result_in_wrong_chart, charts),
        planned("day-month-swapped", "error", _day_month_swapped),
        planned("day-month-swapped", "trap", _drawn_later),
        planned("allergy-kept-after-negative-test", "error", _negative_test, False),
        planned("allergy-kept-after-negative-test", "trap", _negative_test, True),
        planned("smoker-became-never-smoker", "error", _smoking, True),
        planned("smoker-became-never-smoker", "trap", _smoking, False),
        planned("after-drink-glucose-coded-fasting", "error", _tolerance_test, FASTING),
        planned("after-drink-glucose-coded-fasting", "trap", _tolerance_test, AFTER_DRINK),
        planned("weekly-drug-ordered-daily", "error", _methotrexate, 1, "d", "once daily"),
        planned("weekly-drug-weekly", "ordinary", _methotrexate, 1, "wk", "once weekly"),
        planned("weekly-drug-ordered-daily", "trap", _methotrexate, 7, "d", "once every 7 days"),
        planned("result-in-wrong-chart", "trap", _outside_result),
    ]


def _once(planter: Planter) -> Planter:
    return lambda chart, rng: None if chart.change_count else planter(chart, rng)


class _Models:
    """Existing records to copy, so that added ones have the same shape as the others."""

    def __init__(self, charts: list[Chart]):
        self.copies: dict[str, str] = {}
        everything = [record for chart in charts for record in chart.records]
        self.any_allergy = next(r for r in everything if r["resourceType"] == "AllergyIntolerance")
        self.tablet_order = next(
            r for r in everything if r["resourceType"] == "MedicationRequest" and _has_tablets(r)
        )
        self._by_type = {
            "Condition": _first(everything, "Condition", "encounter"),
            "MedicationRequest": _first(everything, "MedicationRequest", "encounter"),
            "Observation": next(
                r for r in everything if category_of(r) == "laboratory" and "valueQuantity" in r
            ),
        }

    def add(
        self, chart: Chart, rng: Random, kind: str, name: tuple, visit: Record | None
    ) -> Record:
        own = next((r for r in chart.of(kind) if self._same_shape(r)), None)
        model = own or self._by_type[kind]
        record = deepcopy(model)
        record["id"] = new_id(chart.patient["id"], rng)
        self.copies[record["id"]] = self.copies.get(model["id"], model["id"])
        record["subject"] = {"reference": reference(chart.patient)}
        record.pop("encounter", None)
        if visit:
            record["encounter"] = {"reference": reference(visit)}
        system = {"Condition": SNOMED, "MedicationRequest": RXNORM, "Observation": LOINC}[kind]
        set_concept(record, make_concept(system, *name))
        chart.records.append(record)
        return record

    @staticmethod
    def _same_shape(record: Record) -> bool:
        if record["resourceType"] == "Observation":
            return category_of(record) == "laboratory" and "valueQuantity" in record
        return "encounter" in record

    def condition(
        self,
        chart: Chart,
        rng: Random,
        name: tuple,
        visit: Record,
        active=True,
        verified="confirmed",
    ) -> Record:
        added = self.add(chart, rng, "Condition", name, visit)
        added.pop("abatementDateTime", None)
        added["onsetDateTime"] = added["recordedDate"] = visit["period"]["start"]
        added["clinicalStatus"] = _coded(STATUS, "active" if active else "inactive")
        added["verificationStatus"] = _coded(VERIFICATION, verified)
        return added

    def order(
        self,
        chart: Chart,
        rng: Random,
        drug: tuple,
        visit: Record,
        tablets: int,
        text: str,
        repeat: dict,
    ) -> Record:
        added = self.add(chart, rng, "MedicationRequest", drug, visit)
        self.copies[added["id"]] = self.tablet_order["id"]
        for field in ("reasonReference", "reasonCode", "dispenseRequest", "note"):
            added.pop(field, None)
        added |= {"status": "active", "intent": "order", "authoredOn": visit["period"]["start"]}
        dose = {"value": tablets, "unit": "{tbl}", "system": UCUM, "code": "{tbl}"}
        added["dosageInstruction"] = [
            {"text": text, "timing": {"repeat": repeat}, "doseAndRate": [{"doseQuantity": dose}]}
        ]
        return added

    def lab(
        self, chart: Chart, rng: Random, name: tuple, visit: Record | None, taken: str, issued: str
    ) -> Record:
        added = self.add(chart, rng, "Observation", name, visit)
        for field in ("referenceRange", "interpretation", "note"):
            added.pop(field, None)
        added |= {"status": "final", "effectiveDateTime": taken, "issued": issued}
        return added


def _order_for_pressure(models, chart, rng, drug) -> Change | None:
    visits = visits_with_pressure(chart)
    if not visits:
        return None
    pressure = _active(chart, HYPERTENSION)
    order = _four_times_daily(models, chart, rng, drug, rng.choice(visits), pressure, HYPERTENSION)
    return Change((order["id"],), f"{drug[1]} for high blood pressure")


def _order_for_anxiety(models, chart, rng) -> Change | None:
    visits = [v for v in _visits(chart) if _age(chart, v) >= 40]
    if not _active(chart, HYPERTENSION) or not visits or _mentions(chart, ITCH_OR_ANXIETY):
        return None
    visit = rng.choice(visits)
    anxiety = models.condition(chart, rng, ANXIETY, visit)
    order = _four_times_daily(models, chart, rng, HYDROXYZINE, visit, anxiety, ANXIETY)
    return Change((order["id"],), "hydroxyzine for anxiety", also_changed=(anxiety["id"],))


def _four_times_daily(models, chart, rng, drug, visit, reason, reason_name) -> Record:
    text = "Take 1 tablet by mouth four times daily"
    order = models.order(chart, rng, drug, visit, 1, text, _every(1, "d", times=4))
    order["reasonCode"] = [make_concept(SNOMED, *reason_name)]
    order["reasonReference"] = [{"reference": reference(reason)}]
    return order


def _tolerance_test(models, chart, rng, second_name) -> Change | None:
    if _mentions(chart, DIABETES) or _mentions(chart, PREGNANCY):
        return None
    glucose_days = {
        r["effectiveDateTime"][:10]
        for r in chart.of("Observation")
        if "glucose" in text_of(r).lower()
    }
    needed = timedelta(hours=2, minutes=30)
    others = _visits(chart, None)

    def fits(visit: Record) -> bool:
        end = _start(visit) + needed
        clear = all(v is visit or _end(v) <= _start(visit) or _start(v) > end for v in others)
        return (
            clear
            and end <= _last_moment(chart)
            and visit["period"]["start"][:10] not in glucose_days
        )

    visits = [v for v in _visits(chart) if _age(chart, v) >= 18 and fits(v)]
    if not visits:
        return None
    visit = rng.choice(visits)
    start = _start(visit)
    _extend(visit, max(_end(visit), start + needed))
    before, after = start + timedelta(minutes=10), start + timedelta(hours=2, minutes=10)
    issued = (start + timedelta(hours=2, minutes=20)).isoformat(timespec="milliseconds")
    procedure = _procedure(chart, rng, TOLERANCE_TEST, visit)
    procedure["performedPeriod"] = {"start": before.isoformat(), "end": after.isoformat()}
    results = []
    for name, taken, low, high in ((FASTING, before, 82, 95), (second_name, after, 128, 138)):
        result = models.lab(chart, rng, name, visit, taken.isoformat(), issued)
        set_quantity(result, rng.randint(low, high), unit="mg/dL")
        results.append(result)
    return Change(
        (results[1]["id"],),
        f"glucose {value_of(results[0])}, then {value_of(results[1])} coded {second_name[0]}",
        also_changed=(results[0]["id"], procedure["id"], visit["id"]),
    )


def _methotrexate(models, chart, rng, period, unit, words) -> Change | None:
    visits = [v for v in _visits(chart) if _age(chart, v) >= 18]
    if not visits or _mentions(chart, CANCER) or _mentions(chart, PREGNANCY):
        return None
    visit = rng.choice(visits)
    arthritis, added = _active(chart, ARTHRITIS), ()
    if not arthritis:
        arthritis = models.condition(chart, rng, ARTHRITIS, visit)
        added = (arthritis["id"],)
    text = f"Take 6 tablets by mouth {words}"
    order = models.order(chart, rng, METHOTREXATE, visit, 6, text, _every(period, unit))
    order["reasonReference"] = [{"reference": reference(arthritis)}]
    return Change((order["id"],), f"methotrexate 15 mg {words}", also_changed=added)


def _smoking(models, chart, rng, is_wrong) -> Change | None:
    answers = sorted(
        (r for r in chart.of("Observation") if code_of(r) == SMOKING_STATUS),
        key=lambda r: moment(r["effectiveDateTime"]),
    )
    days = {answer["effectiveDateTime"][:10] for answer in answers}
    if (
        len(answers) < 3
        or len(days) < len(answers)
        or chart.age_at(answers[0]["effectiveDateTime"]) < 25
        or any(answer["status"] != "final" for answer in answers)
        or _mentions(chart, SMOKING)
    ):
        return None
    middle = len(answers) - 2
    if is_wrong:
        statuses = [DAILY_SMOKER] * middle + [EX_SMOKER, NEVER_SMOKED]
    else:
        statuses = [NEVER_SMOKED] + [DAILY_SMOKER] * middle + [EX_SMOKER]
    for answer, status in zip(answers, statuses, strict=True):
        answer["valueCodeableConcept"] = make_concept(SNOMED, *status)
    ids = [answer["id"] for answer in answers]
    return Change(tuple(ids), " to ".join(status[1] for status in dict.fromkeys(statuses)))


def _negative_test(models, chart, rng, is_resolved) -> Change | None:
    visits = _visits(chart)
    pairs = [(a, b) for a in visits for b in visits if _start(b) - _start(a) >= 183 * DAY]
    if (
        not pairs
        or chart.of("AllergyIntolerance")
        or _mentions(chart, ASTHMA)
        or PENICILLINS.search(_drugs(chart))
    ):
        return None
    first, second = rng.choice(pairs)
    entry = _allergy(models, chart, rng, PENICILLIN, first, "resolved" if is_resolved else "active")
    test = _procedure(chart, rng, ALLERGY_TEST, second)
    test["code"]["text"] = "Oral amoxicillin challenge for penicillin allergy"
    test["performedDateTime"] = second["period"]["start"]
    test["outcome"] = make_concept(SNOMED, *NEGATIVE)
    test["outcome"]["text"] = "Negative, amoxicillin tolerated without reaction"
    records = [entry]
    if is_resolved:
        records.append(_allergy(models, chart, rng, SULFONAMIDE, first, "active"))
    return Change(
        tuple(r["id"] for r in records),
        f"penicillin allergy {'resolved' if is_resolved else 'still active'} after a negative test",
        also_changed=(test["id"],),
    )


def _two_diabetes_types(models, chart, rng, is_refuted) -> Change | None:
    much_later = visits_long_after_type_2(chart)
    if not much_later:
        return None
    second = _active(chart, TYPE_2)
    later = [v for v in _visits(chart) if _start(v) > moment(second["onsetDateTime"])]
    added = []
    if "metformin" not in _drugs(chart):
        text = "Take 1 tablet by mouth twice daily"
        order = models.order(chart, rng, METFORMIN, later[0], 1, text, _every(1, "d", times=2))
        added.append(order["id"])
    first = models.condition(
        chart,
        rng,
        TYPE_1,
        rng.choice(much_later),
        active=not is_refuted,
        verified="refuted" if is_refuted else "confirmed",
    )
    first["category"] = [
        _coded("http://terminology.hl7.org/CodeSystem/condition-category", "encounter-diagnosis")
    ]
    return Change(
        (second["id"], first["id"]),
        f"type 2 active, type 1 {'refuted' if is_refuted else 'active'}",
        also_changed=tuple(added),
    )


def visits_long_after_type_2(chart: Chart) -> list[Record]:
    """Visits a year or more after type 2 diabetes began, for patients with no other type."""
    second = _active(chart, TYPE_2)
    codes = [code_of(condition) for condition in chart.of("Condition")]
    if (
        not second
        or codes.count(TYPE_2[0]) != 1
        or TYPE_1[0] in codes
        or chart.age_at(second["onsetDateTime"]) < 40
        or "insulin" in _drugs(chart)
    ):
        return []
    onset = moment(second["onsetDateTime"])
    return [v for v in _visits(chart) if _start(v) - onset >= 366 * DAY]


def visits_with_pressure(chart: Chart) -> list[Record]:
    """Visits after high blood pressure began, for patients with no other use for hydroxyzine."""
    pressure = _active(chart, HYPERTENSION)
    if not pressure or _mentions(chart, ITCH_OR_ANXIETY):
        return []
    onset = moment(pressure["onsetDateTime"])
    return [v for v in _visits(chart) if _start(v) > onset and _age(chart, v) >= 40]


def _drugs(chart: Chart) -> str:
    return " ".join(text_of(order) for order in chart.of("MedicationRequest")).lower()


def _result_in_wrong_chart(models, chart, rng, charts) -> Change | None:
    options = [
        (other, result)
        for other in charts
        if other is not chart and not other.change_count and _are_similar(chart, other)
        for result in other.available("Observation")
        if code_of(result) in POTASSIUM
        and result.get("status") == "final"
        and "encounter" in result
        and 3.5 <= (value_of(result) or 0) <= 5.1
        and _could_belong_to(chart, result)
    ]
    if not options:
        return None
    other, result = rng.choice(options)
    other.records.remove(result)
    other.record_change([result["id"]])
    result["subject"]["reference"] = reference(chart.patient)
    chart.records.append(result)
    return Change((result["id"],), f"potassium {value_of(result)} from another patient's visit")


def _are_similar(chart: Chart, other: Chart) -> bool:
    apart = abs(birth_date(chart.patient) - birth_date(other.patient))
    return birth_sex(chart.patient) == birth_sex(other.patient) and apart < timedelta(days=5 * 365)


def _could_belong_to(chart: Chart, result: Record) -> bool:
    taken = moment(result["effectiveDateTime"])
    day = taken.date()
    return (
        chart.age_at(result["effectiveDateTime"]) >= 18
        and taken <= _last_moment(chart)
        and all(not _start(v).date() <= day <= _end(v).date() for v in _visits(chart, None))
        and _is_far_from_potassium(chart, taken, 7 * DAY)
    )


def _outside_result(models, chart, rng) -> Change | None:
    visits = _visits(chart, None)
    days = [
        _end(before) + (_start(after) - _end(before)) / 2
        for before, after in itertools.pairwise(visits)
        if _start(after) - _end(before) > 20 * DAY and _age(chart, before) >= 18
    ]
    days = [day for day in days if _is_far_from_potassium(chart, day, 8 * DAY)]
    if not days:
        return None
    taken = rng.choice(days).replace(microsecond=0)
    earlier = [
        r
        for r in chart.of("Observation")
        if code_of(r) in POTASSIUM and moment(r["effectiveDateTime"]) < taken
    ]
    last = max(earlier, key=lambda r: moment(r["effectiveDateTime"]), default=None)
    issued = (taken + DAY).isoformat(timespec="milliseconds")
    result = models.lab(chart, rng, SERUM_POTASSIUM, None, taken.isoformat(), issued)
    set_quantity(result, value_of(last) if last else 4.2, unit="mmol/L")
    result["performer"] = [{"display": "Outside laboratory"}]
    return Change((result["id"],), f"potassium {value_of(result)} from an outside lab")


def _is_far_from_potassium(chart: Chart, when: datetime, gap: timedelta) -> bool:
    return all(
        abs(moment(r["effectiveDateTime"]) - when) > gap
        for r in chart.of("Observation")
        if code_of(r) in POTASSIUM
    )


def _day_month_swapped(models, chart, rng) -> Change | None:
    visits = _visits(chart, None)
    options = []
    for visit in _visits(chart):
        labs, day = _labs_of(chart, visit), _start(visit).date()
        if (
            len(labs) < 3
            or _end(visit).date() != day
            or day.day > 12
            or abs(day.day - day.month) < 2
        ):
            continue
        swapped = _start(visit).replace(month=day.day, day=day.month)
        is_lonely = all(abs(_start(v) - swapped) > 7 * DAY for v in visits if v is not visit)
        in_life = birth_date(chart.patient) < swapped.date() and swapped <= _last_moment(chart)
        same_day = all(moment(lab["effectiveDateTime"]).date() == day for lab in labs)
        if is_lonely and in_life and same_day:
            options.append((visit, labs))
    if not options:
        return None
    visit, labs = rng.choice(options)
    for lab in labs:
        text = lab["effectiveDateTime"]
        lab["effectiveDateTime"] = f"{text[:4]}-{text[8:10]}-{text[5:7]}{text[10:]}"
        _issue_an_hour_later(lab)
    new_day = labs[0]["effectiveDateTime"][:10]
    return Change(
        tuple(lab["id"] for lab in labs),
        f"visit on {visit['period']['start'][:10]}, {len(labs)} results dated {new_day}",
    )


def _drawn_later(models, chart, rng) -> Change | None:
    visits = _visits(chart, None)

    def is_free(visit: Record) -> bool:
        after = [_start(v) - _end(visit) for v in visits if _start(v) > _start(visit)]
        return all(gap > 14 * DAY for gap in after) and _end(visit) + 6 * DAY <= _last_moment(chart)

    options = [(v, labs) for v in _visits(chart) if (labs := _labs_of(chart, v)) and is_free(v)]
    if not options:
        return None
    visit, labs = rng.choice(options)
    for lab in labs:
        lab["effectiveDateTime"] = (moment(lab["effectiveDateTime"]) + 5 * DAY).isoformat()
        _issue_an_hour_later(lab)
        lab["note"] = [{"text": "Sample drawn 5 days after the visit, as ordered at the visit."}]
    return Change(
        tuple(lab["id"] for lab in labs),
        f"visit on {visit['period']['start'][:10]}, {len(labs)} results drawn 5 days later",
    )


def _issue_an_hour_later(lab: Record) -> None:
    taken = moment(lab["effectiveDateTime"])
    lab["issued"] = (taken + timedelta(hours=1)).isoformat(timespec="milliseconds")


def _labs_of(chart: Chart, visit: Record) -> list[Record]:
    return [
        r
        for r in chart.of("Observation")
        if category_of(r) == "laboratory"
        and r.get("encounter", {}).get("reference") == reference(visit)
    ]


def _allergy(
    models: _Models, chart: Chart, rng: Random, name: tuple, visit: Record, status: str
) -> Record:
    entry = {
        "resourceType": "AllergyIntolerance",
        "id": chart.new_id(rng),
        "clinicalStatus": _coded(ALLERGY_STATUS, status),
        "verificationStatus": _coded(ALLERGY_VERIFICATION, "confirmed"),
        "type": "allergy",
        "category": ["medication"],
        "criticality": "low",
        "code": make_concept(SNOMED, *name),
        "patient": {"reference": reference(chart.patient)},
        "encounter": {"reference": reference(visit)},
        "recordedDate": visit["period"]["start"],
    }
    chart.records.append(entry)
    models.copies[entry["id"]] = models.any_allergy["id"]
    return entry


def _procedure(chart: Chart, rng: Random, name: tuple, visit: Record) -> Record:
    procedure = {
        "resourceType": "Procedure",
        "id": chart.new_id(rng),
        "status": "completed",
        "code": make_concept(SNOMED, *name),
        "subject": {"reference": reference(chart.patient)},
        "encounter": {"reference": reference(visit)},
    }
    chart.records.append(procedure)
    return procedure


def _has_tablets(order: Record) -> bool:
    return any(
        dose.get("doseQuantity", {}).get("code") == "{tbl}"
        for dosage in order.get("dosageInstruction", [])
        for dose in dosage.get("doseAndRate", [])
    )


def _first(records: list[Record], kind: str, field: str) -> Record:
    return next(r for r in records if r["resourceType"] == kind and field in r)


def _every(period: int, unit: str, times: int = 1) -> dict:
    return {"frequency": times, "period": period, "periodUnit": unit}


def _coded(system: str, code: str) -> Record:
    return {"coding": [{"system": system, "code": code}]}


def _active(chart: Chart, name: tuple[str, str]) -> Record | None:
    return next(
        (
            c
            for c in chart.of("Condition")
            if code_of(c) == name[0] and c["clinicalStatus"]["coding"][0]["code"] == "active"
        ),
        None,
    )


def _mentions(chart: Chart, words: re.Pattern[str]) -> bool:
    return any(
        words.search(coding.get("display", ""))
        for condition in chart.of("Condition")
        for coding in concept(condition).get("coding", [])
    )


def _visits(chart: Chart, kind: str | None = OUTPATIENT) -> list[Record]:
    visits = [
        v
        for v in chart.of("Encounter")
        if (kind is None or v["class"]["code"] == kind) and _end(v) <= _last_moment(chart)
    ]
    return sorted(visits, key=_start)


def _extend(visit: Record, end: datetime) -> None:
    visit["period"]["end"] = end.isoformat()
    for participant in visit.get("participant", []):
        participant["period"] = dict(visit["period"])


def _age(chart: Chart, visit: Record) -> float:
    return chart.age_at(visit["period"]["start"])


def _start(visit: Record) -> datetime:
    return moment(visit["period"]["start"])


def _end(visit: Record) -> datetime:
    return moment(visit["period"]["end"])


def _last_moment(chart: Chart) -> datetime:
    return moment(chart.patient.get("deceasedDateTime", f"{DATA_END}T00:00:00-05:00"))


RARE_PATIENTS = (visits_long_after_type_2, visits_with_pressure)
