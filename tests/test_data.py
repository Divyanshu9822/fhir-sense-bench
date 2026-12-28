"""Checks the published data itself, without using the code that planted the changes."""

import json
from collections import Counter
from pathlib import Path

import pytest

from fhir_sense_bench.dataset import read_records
from fhir_sense_bench.fhir import code_of, moment, text_of, value_of
from fhir_sense_bench.spec import load_all_specs, load_spec

ROOT = Path(__file__).parents[1]
WEIGHT_PERCENTILES = {"77606-2", "59576-9"}


@pytest.fixture(scope="module", params=["dev", "test", "sealed", "test-2", "follow-up", "sealed-2"])
def folder(request):
    return ROOT / "data" / request.param


@pytest.fixture(scope="module")
def clean(folder):
    return {record["id"]: record for record in read_records(folder / "clean")}


@pytest.fixture(scope="module")
def changed(folder):
    return {record["id"]: record for record in read_records(folder / "changed")}


@pytest.fixture(scope="module")
def changes(folder):
    return json.loads((folder / "answer-key.json").read_text())["changes"]


@pytest.fixture
def planted(changes, changed):
    def find(kind):
        return [[changed[i] for i in c["record_ids"]] for c in changes if c["kind"] == kind]

    return find


def test_every_type_is_planted_ten_times(changes, folder):
    specs = load_all_specs(ROOT / "spec")
    spec = specs.get(folder.name, specs["open"])
    planted = Counter((c["group"], c["kind"]) for c in changes if c["group"] != "ordinary")
    expected = [("error", kind) for kind in spec.error_types]
    expected += [("trap", kind) for kind in spec.traps]
    assert planted == dict.fromkeys(expected, 10)


def test_every_difference_is_in_the_key(changes, clean, changed):
    listed = {i for c in changes for i in (*c["record_ids"], *c["also_changed"])}
    different = {i for i, record in changed.items() if clean.get(i) != record}
    assert different <= listed
    removed = {code_of(clean[i]) for i in clean.keys() - changed.keys()}
    assert removed <= WEIGHT_PERCENTILES


def test_every_listed_change_is_real(changes, clean, changed):
    for change in changes:
        if change["note"] == "diastolic listed first":
            continue
        assert any(clean.get(i) != changed[i] for i in change["record_ids"]), change["note"]


def test_no_record_is_used_by_two_changes(changes):
    used = Counter(i for c in changes for i in c["record_ids"])
    shared = {i for i, count in used.items() if count > 1}
    assert not shared


def test_links_still_resolve(changed):
    ids = set(changed)
    for record in changed.values():
        for field in ("subject", "patient", "encounter"):
            if link := record.get(field, {}).get("reference"):
                assert link.split("/")[1] in ids


def test_duplicate_results_differ_only_by_id(planted):
    for first, second in planted("duplicate-result"):
        assert first["id"] != second["id"]
        assert first | {"id": ""} == second | {"id": ""}


def test_repeat_tests_happen_at_another_time(planted):
    for first, second in planted("repeat-test-same-value"):
        assert first["effectiveDateTime"] != second["effectiveDateTime"]


def test_orders_after_death(planted, changed):
    for (order,) in planted("order-after-death"):
        patient = changed[order["subject"]["reference"].split("/")[1]]
        assert moment(order["authoredOn"]) > moment(patient["deceasedDateTime"])


def test_events_before_birth(planted, changed):
    for (event,) in planted("event-before-birth"):
        patient = changed[event["subject"]["reference"].split("/")[1]]
        assert event["effectiveDateTime"][:10] < patient["birthDate"]


def test_tenfold_results(planted, clean):
    for kind, factor in (("lab-tenfold-high", 10), ("lab-tenfold-low", 0.1)):
        for (result,) in planted(kind):
            assert value_of(result) == pytest.approx(
                value_of(clean[result["id"]]) * factor, abs=0.01
            )


def test_text_only_allergies_keep_their_text(planted):
    for (allergy,) in planted("allergy-text-only"):
        assert code_of(allergy) is None
        assert text_of(allergy)


def test_twins_share_a_birthday_but_not_a_name(planted):
    for first, second in planted("twins"):
        assert first["birthDate"] == second["birthDate"]
        assert first["name"][0]["given"] != second["name"][0]["given"]


def test_believable_records_are_not_dated_in_the_future(planted):
    spec = load_spec(ROOT / "spec")
    fields = ("effectiveDateTime", "issued", "recordedDate", "authoredOn")
    for trap in spec.traps:
        for records in planted(trap):
            for record in records:
                assert all(record.get(field, "")[:10] <= "2026-12-01" for field in fields), trap


def test_dose_units_do_not_reveal_planted_doses(clean):
    doses = [
        dose["doseQuantity"]
        for record in clean.values()
        for dosage in record.get("dosageInstruction", [])
        for dose in dosage.get("doseAndRate", [])
        if "doseQuantity" in dose
    ]
    assert sum("code" in dose for dose in doses) > 100


def test_times_use_the_patients_own_time_zone(changed):
    offsets = {
        record["effectiveDateTime"][-6:]
        for record in changed.values()
        if "effectiveDateTime" in record
    }
    assert offsets <= {"-05:00", "-04:00"}


def _only(changes, changed, kind, group):
    for change in changes:
        if (change["kind"], change["group"]) == (kind, group):
            yield [changed[i] for i in change["record_ids"]]


def test_sealed_blood_pressures(changes, changed):
    for group, is_wrong in (("error", True), ("trap", False)):
        for (record,) in _only(changes, changed, "diastolic-above-systolic", group):
            value = {
                part["code"]["coding"][0]["code"]: part["valueQuantity"]["value"]
                for part in record["component"]
            }
            assert (value["8462-4"] > value["8480-6"]) == is_wrong


def test_sealed_hospital_stays(changes, changed):
    for group, overlap in (("error", True), ("trap", False)):
        for first, second in _only(changes, changed, "overlapping-hospital-stays", group):
            starts, ends = moment(second["period"]["start"]), moment(first["period"]["end"])
            assert (starts < ends) == overlap


def test_sealed_parts_and_totals(changes, changed):
    for total, part in _only(changes, changed, "part-larger-than-total", "error"):
        assert value_of(part) > value_of(total)
        assert part["effectiveDateTime"] == total["effectiveDateTime"]


def test_sealed_child_weights(changes, changed):
    for weights in _only(changes, changed, "child-weight-carried-forward", "error"):
        assert len({value_of(weight) for weight in weights}) == 1


def test_units_wrong_throughout(changes, clean, changed):
    for group, factor in (("error", 1), ("trap", 10)):
        for results in _only(changes, changed, "unit-wrong-throughout", group):
            assert len(results) >= 4
            for result in results:
                before = clean[result["id"]]
                assert value_of(result) == pytest.approx(value_of(before) * factor, rel=0.01)
                assert result["valueQuantity"]["code"] != before["valueQuantity"]["code"]


def test_wrong_charts_hold_another_patients_visit(changes, changed):
    for (result,) in _only(changes, changed, "result-in-wrong-chart", "error"):
        visit = changed[result["encounter"]["reference"].split("/")[1]]
        assert visit["subject"] != result["subject"]


def test_swapped_dates_swap_back_to_the_visit(changes, changed):
    for results in _only(changes, changed, "day-month-swapped", "error"):
        for result in results:
            taken = result["effectiveDateTime"][:10]
            visit = changed[result["encounter"]["reference"].split("/")[1]]
            assert taken != visit["period"]["start"][:10]
            year, day, month = taken.split("-")
            assert visit["period"]["start"][:10] == f"{year}-{month}-{day}"


def test_nobody_gets_two_changes_in_the_second_sealed_set():
    key = json.loads((ROOT / "data" / "sealed-2" / "answer-key.json").read_text())
    patients = Counter(change["patient"] for change in key["changes"])
    assert max(patients.values()) == 1


def test_added_orders_name_the_record_they_copy(changes, clean, changed):
    copies = {new: old for change in changes for new, old in change["copies"].items()}
    for record_id, record in changed.items():
        if record["resourceType"] == "MedicationRequest" and record_id not in clean:
            assert record_id in copies
