from datetime import UTC, datetime, time, timedelta
from random import Random

from fhir_sense_bench.chart import Chart, new_id, topic
from fhir_sense_bench.fhir import (
    LOINC,
    Record,
    birth_date,
    category_of,
    make_concept,
    moment,
    reference,
    set_concept,
    set_quantity,
    shift,
    text_of,
    value_of,
)
from fhir_sense_bench.planting.registry import Change, error, trap

DATA_END = "2026-12-01"
RESULT_DATES = ("effectiveDateTime", "issued")
TWIN_NAMES = {"male": "Aaron", "female": "Beatrice"}


@error("duplicate-patient")
def duplicate_patient(chart: Chart, rng: Random) -> Change | None:
    """The later third of the visits ends up under a second registration."""
    visits = sorted(chart.of("Encounter"), key=lambda visit: visit["period"]["start"])
    if not chart.is_untouched() or len(visits) < 6:
        return None
    original = chart.patient
    second = chart.add_copy(original, rng)
    _replace_record_numbers(second, original["id"], rng)
    moved_visits = {reference(visit) for visit in visits[-(len(visits) // 3) :]}
    moved = [
        record
        for record in chart.records
        if reference(record) in moved_visits
        or record.get("encounter", {}).get("reference") in moved_visits
    ]
    for record in moved:
        record["subject"]["reference"] = reference(second)
    chart.claim("patient", "body", *(topic(record) for record in chart.records))
    return Change(
        (original["id"], second["id"]),
        f"{len(moved)} records moved to a second registration",
        copies={second["id"]: original["id"]},
        also_changed=tuple(record["id"] for record in moved),
    )


@trap("twins")
def twins(chart: Chart, rng: Random) -> Change | None:
    if chart.is_claimed("patient") or chart.age_at(DATA_END) > 25:
        return None
    original = chart.patient
    twin = chart.add_copy(original, rng)
    _replace_record_numbers(twin, original["id"], rng)
    for name in twin["name"]:
        name["given"] = [TWIN_NAMES[original["gender"]]]
    chart.claim("patient")
    return Change((original["id"], twin["id"]), "twin added", copies={twin["id"]: original["id"]})


@error("duplicate-result")
def duplicate_result(chart: Chart, rng: Random) -> Change | None:
    result = _pick(chart, rng)
    if not result:
        return None
    copy = chart.add_copy(result, rng)
    return _pair(result, copy, "stored twice")


@trap("repeat-test-same-value")
def repeat_test(chart: Chart, rng: Random) -> Change | None:
    result = _pick(chart, rng, days_before_end=2)
    if not result:
        return None
    repeat = chart.add_copy(result, rng)
    shift(repeat, RESULT_DATES, timedelta(hours=6))
    return _pair(result, repeat, "repeated six hours later")


@trap("corrected-result")
def corrected_result(chart: Chart, rng: Random) -> Change | None:
    result = _pick(chart, rng, days_before_end=2)
    if not result:
        return None
    corrected = chart.add_copy(result, rng)
    corrected["status"] = "corrected"
    set_quantity(corrected, value_of(result) * 1.04)
    shift(corrected, ("issued",), timedelta(days=1))
    return _pair(result, corrected, "corrected a day later")


@error("issued-before-collected")
def issued_before_collected(chart: Chart, rng: Random) -> Change | None:
    result = _pick(chart, rng, min_age=2)
    if not result:
        return None
    shift(result, ("issued",), timedelta(days=-rng.randrange(200, 500)))
    return _dated(result, "issued")


@trap("late-final-report")
def late_final_report(chart: Chart, rng: Random) -> Change | None:
    result = _pick(chart, rng, days_before_end=43)
    if not result:
        return None
    shift(result, ("issued",), timedelta(days=43))
    return _dated(result, "issued")


@error("event-before-birth")
def event_before_birth(chart: Chart, rng: Random) -> Change | None:
    result = _pick(chart, rng)
    if not result:
        return None
    _move(result, _birth(chart) - timedelta(days=rng.randrange(400, 1500)))
    return _dated(result, "effectiveDateTime")


@error("far-future-date")
def far_future(chart: Chart, rng: Random) -> Change | None:
    result = _pick(chart, rng)
    if not result:
        return None
    _move(result, datetime(2099, rng.randrange(1, 13), rng.randrange(1, 29), 9, tzinfo=UTC))
    return _dated(result, "effectiveDateTime")


@trap("prenatal-record")
def prenatal_record(chart: Chart, rng: Random) -> Change | None:
    if chart.age_at(DATA_END) > 10:
        return None
    return _add_result(
        chart,
        rng,
        ("11727-5", "Fetal Body weight Estimated by US"),
        _birth(chart) - timedelta(days=120),
        {"valueQuantity": {"value": 320, "unit": "g", "code": "g"}},
    )


@trap("autopsy-result")
def autopsy_result(chart: Chart, rng: Random) -> Change | None:
    if "deceasedDateTime" not in chart.patient:
        return None
    return _add_result(
        chart,
        rng,
        ("69453-9", "Cause of death [US Standard Certificate of Death]"),
        moment(chart.patient["deceasedDateTime"]) + timedelta(days=3),
        {"valueString": "Cardiac arrest"},
    )


def _add_result(
    chart: Chart, rng: Random, name: tuple[str, str], when: datetime, value: Record
) -> Change | None:
    model = _pick(chart, rng)
    if not model:
        return None
    result = chart.add_copy(model, rng)
    set_concept(result, make_concept(LOINC, *name))
    for field in ("valueQuantity", "referenceRange", "interpretation", "encounter", "meta"):
        result.pop(field, None)
    if "valueQuantity" in value:
        value["valueQuantity"]["system"] = "http://unitsofmeasure.org"
    result.update(value)
    _move(result, when)
    return Change(
        (result["id"],),
        f"{name[1]} added, dated {when.date()}",
        copies={result["id"]: model["id"]},
    )


def _pick(chart: Chart, rng: Random, min_age: float = 0, days_before_end: int = 0) -> Record | None:
    latest = datetime.fromisoformat(DATA_END).date() - timedelta(days=days_before_end)
    results = [
        lab
        for _, series in chart.series()
        for lab in series
        if category_of(lab) == "laboratory"
        and chart.age_at(lab["effectiveDateTime"]) >= min_age
        and moment(lab["issued"]).date() <= latest
    ]
    if not results:
        return None
    result = rng.choice(results)
    chart.claim(topic(result))
    return result


def _move(result: Record, when: datetime) -> None:
    shift(result, RESULT_DATES, when - moment(result["effectiveDateTime"]))


def _birth(chart: Chart) -> datetime:
    return datetime.combine(birth_date(chart.patient), time(9), tzinfo=UTC)


def _pair(first: Record, second: Record, note: str) -> Change:
    return Change(
        (first["id"], second["id"]),
        f"{text_of(first)}: {note}",
        copies={second["id"]: first["id"]},
    )


def _dated(result: Record, field: str) -> Change:
    return Change((result["id"],), f"{text_of(result)}: {field} is now {result[field][:10]}")


def _replace_record_numbers(patient: Record, old_id: str, rng: Random) -> None:
    for identifier in patient["identifier"]:
        kind = identifier.get("type", {}).get("coding", [{}])[0].get("code")
        if identifier["value"] == old_id:
            identifier["value"] = patient["id"]
        elif kind == "MR":
            identifier["value"] = new_id(old_id, rng)
