import pytest

from fhir_sense_bench.planting.medications import _is_only_ingredient


@pytest.mark.parametrize(
    ("name", "text", "expected"),
    [
        ("acetaminophen", "Acetaminophen 325 MG Oral Tablet", True),
        ("acetaminophen", "Acetaminophen 300 MG / Codeine Phosphate 15 MG Oral Tablet", False),
        ("epinephrine", "0.3 ML Epinephrine 1 MG/ML Auto-Injector", True),
        ("epinephrine", "4 ML norepinephrine 1 MG/ML Injection", False),
    ],
)
def test_short_names_are_only_used_for_the_same_single_drug(name, text, expected):
    assert _is_only_ingredient(name, text) is expected
