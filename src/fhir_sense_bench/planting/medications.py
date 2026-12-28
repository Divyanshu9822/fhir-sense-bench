import re
from datetime import timedelta
from random import Random

from fhir_sense_bench.chart import Chart, topic
from fhir_sense_bench.fhir import (
    RXNORM,
    UCUM,
    Record,
    code_of,
    concept,
    make_concept,
    moment,
    set_concept,
    shift,
    text_of,
)
from fhir_sense_bench.planting.registry import Change, error, trap
from fhir_sense_bench.planting.vocabulary import BRANDS, DRUG_ABBREVIATIONS, STRENGTHS

SINGLE_STRENGTH_TABLET = re.compile(r"^[^/{]*?(\d+(?:\.\d+)?) MG Oral Tablet")
ONCE_DAILY = {"repeat": {"frequency": 1, "period": 1.0, "periodUnit": "d"}}


@error("dose-text-mismatch")
def dose_text_mismatch(chart: Chart, rng: Random) -> Change | None:
    order = _pick_tablet(chart, rng)
    if not order:
        return None
    strength = _strength(order)
    count = strength if strength >= 4 else 10
    _set_dose(order, count, "{tbl}", "Take 1 tablet by mouth once daily")
    return Change((order["id"],), f"dose field says {count:g} tablets, text says 1")


@trap("dose-in-milligrams")
def dose_in_milligrams(chart: Chart, rng: Random) -> Change | None:
    order = _pick_tablet(chart, rng)
    if not order:
        return None
    strength = _strength(order)
    _set_dose(order, strength * 2, "mg", f"Take 2 tablets ({strength:g} mg each) once daily")
    return Change((order["id"],), f"dose field says {strength * 2:g} mg, text says 2 tablets")


@error("drug-active-and-stopped")
def active_and_stopped(chart: Chart, rng: Random) -> Change | None:
    order = _pick(chart, rng, status="active")
    if not order:
        return None
    stopped = chart.add_copy(order, rng)
    stopped["status"] = "stopped"
    return Change(
        (order["id"], stopped["id"]),
        f"{text_of(order)}: same order stored as active and stopped",
        copies={stopped["id"]: order["id"]},
    )


@trap("strength-change")
def strength_change(chart: Chart, rng: Random) -> Change | None:
    orders = [o for o in chart.available("MedicationRequest") if code_of(o) in STRENGTHS]
    if not orders:
        return None
    old = max(orders, key=lambda order: order["authoredOn"])
    chart.claim(topic(old))
    new = chart.add_copy(old, rng)
    set_concept(new, make_concept(RXNORM, *STRENGTHS[code_of(old)]))
    old["status"], new["status"] = "stopped", "active"
    return Change(
        (old["id"], new["id"]),
        f"{text_of(old)} stopped, {text_of(new)} started",
        copies={new["id"]: old["id"]},
    )


@trap("brand-name-text")
def brand_name(chart: Chart, rng: Random) -> Change | None:
    return _rename(chart, rng, BRANDS)


@trap("drug-abbreviation")
def drug_abbreviation(chart: Chart, rng: Random) -> Change | None:
    return _rename(chart, rng, DRUG_ABBREVIATIONS)


@error("order-after-death")
def order_after_death(chart: Chart, rng: Random) -> Change | None:
    order = _pick(chart, rng) if "deceasedDateTime" in chart.patient else None
    if not order:
        return None
    death = moment(chart.patient["deceasedDateTime"])
    gap = death + timedelta(days=rng.randrange(60, 400)) - moment(order["authoredOn"])
    shift(order, ("authoredOn",), gap)
    return Change((order["id"],), f"ordered {order['authoredOn'][:10]}, died {death.date()}")


@trap("planned-order")
def planned_order(chart: Chart, rng: Random) -> Change | None:
    order = _pick(chart, rng, status="active")
    if not order:
        return None
    order["dosageInstruction"] = [
        {
            "text": "Start next spring, then once a year",
            "timing": {"repeat": {"boundsPeriod": {"start": "2027-04-01"}}},
        }
    ]
    return Change((order["id"],), "start date set to 2027-04-01")


def _pick(chart: Chart, rng: Random, status: str | None = None) -> Record | None:
    return _choose(
        chart, rng, [o for o in _orders(chart) if status is None or o["status"] == status]
    )


def _pick_tablet(chart: Chart, rng: Random) -> Record | None:
    return _choose(chart, rng, [o for o in _orders(chart) if _strength(o)])


def _orders(chart: Chart) -> list[Record]:
    return chart.available("MedicationRequest")


def _choose(chart: Chart, rng: Random, orders: list[Record]) -> Record | None:
    if not orders:
        return None
    order = rng.choice(orders)
    chart.claim(topic(order))
    return order


def _strength(order: Record) -> float | None:
    match = SINGLE_STRENGTH_TABLET.match(text_of(order))
    return float(match[1]) if match else None


def _set_dose(order: Record, value: float, unit: str, text: str) -> None:
    quantity = {"value": value, "unit": unit, "system": UCUM, "code": unit}
    order["dosageInstruction"] = [
        {"text": text, "timing": ONCE_DAILY, "doseAndRate": [{"doseQuantity": quantity}]}
    ]


def _rename(chart: Chart, rng: Random, names: dict[str, str]) -> Change | None:
    options = [
        (order, short)
        for order in _orders(chart)
        for name, short in names.items()
        if _is_only_ingredient(name, text_of(order))
    ]
    if not options:
        return None
    order, short = rng.choice(options)
    chart.claim(topic(order))
    before = text_of(order)
    concept(order)["text"] = f"{short} {_amount(before)}".strip()
    return Change((order["id"],), f"text {before} became {text_of(order)}")


def _is_only_ingredient(name: str, text: str) -> bool:
    return " / " not in text and bool(re.search(rf"\b{name}\b", text, re.IGNORECASE))


def _amount(text: str) -> str:
    match = re.search(r"\d+(?:\.\d+)? MG(?![/\w])", text)
    return match[0].lower() if match else ""
