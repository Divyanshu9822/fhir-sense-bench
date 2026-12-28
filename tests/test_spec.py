from pathlib import Path

import pytest
import yaml

from fhir_sense_bench.spec import SpecError, load_spec

SPEC = Path(__file__).parents[1] / "spec"


@pytest.fixture
def editable_spec(tmp_path):
    for name in ("error_types.yaml", "traps.yaml"):
        (tmp_path / name).write_text((SPEC / name).read_text())

    def edit(name, change):
        path = tmp_path / name
        content = yaml.safe_load(path.read_text())
        change(content)
        path.write_text(yaml.safe_dump(content))
        return tmp_path

    return edit


def test_every_family_has_error_types():
    spec = load_spec(SPEC)
    assert {error.family for error in spec.error_types.values()} == set(spec.families)


def test_every_source_is_used():
    spec = load_spec(SPEC)
    assert {error.source for error in spec.error_types.values()} == set(spec.sources)


def test_unknown_source_is_rejected(editable_spec):
    folder = editable_spec(
        "error_types.yaml", lambda c: c["error_types"][0].update(source="missing")
    )
    with pytest.raises(SpecError, match="unknown source"):
        load_spec(folder)


def test_trap_must_point_to_an_error_type(editable_spec):
    folder = editable_spec("traps.yaml", lambda c: c["traps"][0].update(looks_like=["missing"]))
    with pytest.raises(SpecError, match="unknown error type"):
        load_spec(folder)


def test_duplicate_id_is_rejected(editable_spec):
    folder = editable_spec("traps.yaml", lambda c: c["traps"].append(c["traps"][0]))
    with pytest.raises(SpecError, match="duplicate id"):
        load_spec(folder)
