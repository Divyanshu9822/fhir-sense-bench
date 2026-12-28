from collections.abc import Callable
from dataclasses import dataclass, field
from random import Random

from fhir_sense_bench.chart import Chart


@dataclass(frozen=True)
class Change:
    record_ids: tuple[str, ...]
    note: str
    variant: str = ""
    copies: dict[str, str] = field(default_factory=dict)
    also_changed: tuple[str, ...] = ()


Planter = Callable[[Chart, Random], Change | None]


@dataclass(frozen=True)
class PlannedChange:
    kind: str
    group: str
    planter: Planter
    share: float = 1


ERRORS: dict[str, Planter] = {}
TRAPS: dict[str, Planter] = {}


def error(name: str) -> Callable[[Planter], Planter]:
    return _register(ERRORS, name)


def trap(name: str) -> Callable[[Planter], Planter]:
    return _register(TRAPS, name)


def _register(target: dict[str, Planter], name: str) -> Callable[[Planter], Planter]:
    def decorate(planter: Planter) -> Planter:
        target[name] = planter
        return planter

    return decorate
