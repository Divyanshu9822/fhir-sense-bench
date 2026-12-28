from fhir_sense_bench.planting import (
    body,
    code_errors,
    identity_timing,
    labs,
    medications,
    problems,
)
from fhir_sense_bench.planting.follow_up import FOLLOW_UP_PLAN
from fhir_sense_bench.planting.registry import ERRORS, TRAPS, Change, PlannedChange, Planter
from fhir_sense_bench.planting.sealed import SEALED_PLAN
from fhir_sense_bench.planting.sealed_2 import RARE_PATIENTS, second_sealed_plan

PLANS = {
    "sealed": lambda charts: SEALED_PLAN,
    "follow-up": lambda charts: FOLLOW_UP_PLAN,
    "sealed-2": second_sealed_plan,
}

RESERVED = {"sealed-2": RARE_PATIENTS}

__all__ = [
    "ERRORS",
    "PLANS",
    "RESERVED",
    "TRAPS",
    "Change",
    "PlannedChange",
    "Planter",
    "body",
    "code_errors",
    "identity_timing",
    "labs",
    "medications",
    "problems",
]
