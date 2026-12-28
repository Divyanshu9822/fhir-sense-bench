from datetime import date, datetime, timedelta
from typing import Any

Record = dict[str, Any]

UCUM = "http://unitsofmeasure.org"
LOINC = "http://loinc.org"
SNOMED = "http://snomed.info/sct"
RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm"
BIRTH_SEX = "http://hl7.org/fhir/us/core/StructureDefinition/us-core-birthsex"

WEIGHT, HEIGHT, BMI = "29463-7", "8302-2", "39156-5"
CONCEPT_FIELD = {"MedicationRequest": "medicationCodeableConcept"}


def reference(record: Record) -> str:
    return f"{record['resourceType']}/{record['id']}"


def concept(record: Record) -> Record:
    return record.get(CONCEPT_FIELD.get(record["resourceType"], "code"), {})


def code_of(record: Record) -> str | None:
    codings = concept(record).get("coding", [])
    return codings[0].get("code") if codings else None


def text_of(record: Record) -> str:
    return concept(record).get("text", "")


def make_concept(system: str, code: str, display: str) -> Record:
    return {"coding": [{"system": system, "code": code, "display": display}], "text": display}


def set_concept(record: Record, value: Record) -> None:
    record[CONCEPT_FIELD.get(record["resourceType"], "code")] = value


def value_of(record: Record) -> float | None:
    return record.get("valueQuantity", {}).get("value")


def set_quantity(record: Record, value: float, unit: str | None = None) -> None:
    quantity = record["valueQuantity"]
    quantity["value"] = round(value, 2)
    if unit:
        quantity.update(unit=unit, system=UCUM, code=unit)


def category_of(record: Record) -> str | None:
    categories = record.get("category") or [{}]
    return categories[0].get("coding", [{}])[0].get("code")


def birth_date(patient: Record) -> date:
    return date.fromisoformat(patient["birthDate"])


def birth_sex(patient: Record) -> str | None:
    return next((e["valueCode"] for e in patient["extension"] if e["url"] == BIRTH_SEX), None)


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text)


def shift(record: Record, fields: tuple[str, ...], by: timedelta) -> None:
    for name in fields:
        if name in record:
            record[name] = _format(moment(record[name]) + by, like=record[name])


def _format(value: datetime, like: str) -> str:
    return value.isoformat(timespec="milliseconds" if "." in like else "seconds")
