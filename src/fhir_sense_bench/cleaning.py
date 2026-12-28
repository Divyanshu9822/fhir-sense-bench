"""Repairs to Synthea's output, so that the clean copy is valid FHIR before anything is planted."""

import re

from fhir_sense_bench.fhir import UCUM, Record, code_of, concept, text_of

OUTSIDE_LINKS = ("Practitioner", "Organization", "Location", "PractitionerRole")
SYNTHEA_ONLY = "http://synthetichealth.github.io/"
TABLET = re.compile(r"\bTablet\b")
INVENTED_CODE = re.compile(r"^X\d")
RETIRED_DISPLAYS = {"714628002": "Prediabetes"}


def has_real_code(record: Record) -> bool:
    return not INVENTED_CODE.match(code_of(record) or "")


def clean(record: Record) -> Record:
    record = _drop_outside_links(record)
    if record["resourceType"] == "Patient":
        record["extension"] = [
            e for e in record["extension"] if not e["url"].startswith(SYNTHEA_ONLY)
        ]
    if record["resourceType"] == "MedicationRequest" and TABLET.search(text_of(record)):
        _add_tablet_unit(record)
    if display := RETIRED_DISPLAYS.get(code_of(record)):
        concept(record)["coding"][0]["display"] = display
    return record


def _add_tablet_unit(order: Record) -> None:
    """Synthea leaves dose units out. Without them, planted doses would be easy to spot."""
    for dosage in order.get("dosageInstruction", []):
        for dose in dosage.get("doseAndRate", []):
            if quantity := dose.get("doseQuantity"):
                quantity.update(unit="{tbl}", system=UCUM, code="{tbl}")


def _drop_outside_links(value):
    """Keep only the display text of links to records that are not part of the data set."""
    if isinstance(value, dict):
        link = value.get("reference")
        if isinstance(link, str) and link.startswith(OUTSIDE_LINKS):
            value = {k: v for k, v in value.items() if k != "reference"}
        return {k: _drop_outside_links(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_drop_outside_links(item) for item in value]
    return value
