import pytest

from fhir_sense_bench.scoring import AnswerKey, Finding, PlantedError, PlantedTrap, Rate, score

KEY = AnswerKey(
    errors=(
        PlantedError("unit-missing", frozenset({"obs-1"})),
        PlantedError("unit-missing", frozenset({"obs-2"})),
        PlantedError("bmi-mismatch", frozenset({"height", "weight", "bmi"})),
    ),
    traps=(PlantedTrap("twins", frozenset({"twin-a", "twin-b"})),),
    total_records=107,
)


def test_right_reason_counts_as_explained():
    result = score(KEY, [Finding("obs-1", "r1", "unit-missing")], clean=[])
    assert result.flagged["unit-missing"] == Rate(1, 2)
    assert result.explained["unit-missing"] == Rate(1, 2)


def test_wrong_reason_is_flagged_but_not_explained():
    result = score(KEY, [Finding("obs-1", "r1", "bmi-mismatch")], clean=[])
    assert result.flagged["unit-missing"] == Rate(1, 2)
    assert result.explained["unit-missing"] == Rate(0, 2)


def test_problem_already_on_clean_copy_earns_nothing():
    finding = Finding("obs-1", "r1", "unit-missing")
    result = score(KEY, [finding], clean=[finding])
    assert result.flagged["unit-missing"] == Rate(0, 2)


def test_any_affected_record_is_enough_and_counts_once():
    findings = [Finding("height", "r1", "bmi-mismatch"), Finding("bmi", "r1", "bmi-mismatch")]
    assert score(KEY, findings, clean=[]).explained["bmi-mismatch"] == Rate(1, 1)


def test_routine_complaint_on_a_copy_earns_nothing():
    key = AnswerKey(
        errors=(PlantedError("duplicate-result", frozenset({"original", "copy"})),),
        traps=(),
        total_records=2,
        copies={"copy": "original"},
    )
    routine = [Finding("original", "no-narrative"), Finding("copy", "no-narrative")]
    assert score(key, routine, clean=routine[:1]).flagged["duplicate-result"] == Rate(0, 1)


def test_flagged_trap_is_a_false_alarm():
    result = score(KEY, [Finding("twin-b", "r1", "duplicate-patient")], clean=[])
    assert result.traps["twins"] == Rate(1, 1)


def test_new_finding_on_untouched_record_is_counted_separately():
    result = score(KEY, [Finding("other", "r1"), Finding("other", "r2")], clean=[])
    assert result.untouched_records == Rate(1, 100)


@pytest.mark.parametrize(
    ("rate", "low", "high"),
    [(Rate(0, 20), 0.0, 0.161), (Rate(18, 20), 0.699, 0.972), (Rate(20, 20), 0.839, 1.0)],
)
def test_wilson_interval(rate, low, high):
    assert rate.interval == pytest.approx((low, high), abs=0.001)
