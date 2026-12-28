from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

SEVERITIES = ("high", "medium", "low")
NEEDS = ("record", "patient", "dataset", "code-table")


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    url: str


@dataclass(frozen=True)
class ErrorType:
    id: str
    family: str
    title: str
    example: str
    severity: str
    needs: str
    source: str


@dataclass(frozen=True)
class Trap:
    id: str
    looks_like: tuple[str, ...]
    title: str
    example: str


@dataclass(frozen=True)
class Spec:
    families: dict[str, str]
    sources: dict[str, Source]
    error_types: dict[str, ErrorType]
    traps: dict[str, Trap]


def load_spec(folder: Path) -> Spec:
    errors = _read(folder / "error_types.yaml")
    traps = _read(folder / "traps.yaml")
    spec = Spec(
        families=errors["families"],
        sources={key: Source(id=key, **value) for key, value in errors["sources"].items()},
        error_types=_index(ErrorType(**item) for item in errors["error_types"]),
        traps=_index(
            Trap(**{**item, "looks_like": tuple(item["looks_like"])}) for item in traps["traps"]
        ),
    )
    _check_references(spec)
    return spec


def load_all_specs(folder: Path) -> dict[str, Spec]:
    """The kinds of mistakes in each data set. Sets not named here hold the open kinds."""
    sealed, added = (load_planted_spec(folder / name) for name in ("sealed", "follow-up"))
    return {
        "open": load_spec(folder),
        "sealed": sealed,
        "follow-up": _join(sealed, added),
        "sealed-2": load_planted_spec(folder / "sealed-2"),
    }


def _join(first: Spec, second: Spec) -> Spec:
    return Spec(
        first.families | second.families,
        first.sources | second.sources,
        first.error_types | second.error_types,
        first.traps | second.traps,
    )


def load_planted_spec(folder: Path) -> Spec:
    """These files keep each trap beside its error and hold the planting steps too."""
    content = _read(folder / "error_types.yaml")
    items = content["error_types"]
    traps = [(item["id"], item.pop("trap")) for item in items]
    for item in items:
        del item["plant"]
    spec = Spec(
        families=content["families"],
        sources={key: Source(id=key, **value) for key, value in content["sources"].items()},
        error_types=_index(ErrorType(**item) for item in items),
        traps=_index(Trap(name, (name,), t["title"], t["example"]) for name, t in traps),
    )
    _check_references(spec)
    return spec


def _read(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _index(items):
    indexed = {}
    for item in items:
        if item.id in indexed:
            raise SpecError(f"duplicate id: {item.id}")
        indexed[item.id] = item
    return indexed


def _check_references(spec: Spec) -> None:
    for error in spec.error_types.values():
        _require(error.family in spec.families, error.id, f"unknown family {error.family}")
        _require(error.source in spec.sources, error.id, f"unknown source {error.source}")
        _require(error.severity in SEVERITIES, error.id, f"unknown severity {error.severity}")
        _require(error.needs in NEEDS, error.id, f"unknown needs {error.needs}")
    for trap in spec.traps.values():
        for target in trap.looks_like:
            _require(target in spec.error_types, trap.id, f"unknown error type {target}")


def _require(condition: bool, item_id: str, message: str) -> None:
    if not condition:
        raise SpecError(f"{item_id}: {message}")
