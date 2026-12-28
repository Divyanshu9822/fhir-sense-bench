#!/bin/sh
# Usage: generate-patients.sh synthea-with-dependencies.jar SEED PATIENTS OUTPUT
# The seed, dates, time zone and single thread make the output the same on every machine.
set -eu

java -Xmx4g -Duser.timezone=America/New_York -jar "$1" \
  -s "$2" -cs "$2" -r 20261201 -e 20261201 -p "$3" \
  --exporter.baseDirectory="$4" \
  --exporter.fhir.bulk_data=true \
  --exporter.hospital.fhir.export=false \
  --exporter.practitioner.fhir.export=false \
  --exporter.years_of_history=10 \
  --exporter.fhir.included_resources=Patient,Encounter,Condition,Observation,MedicationRequest,AllergyIntolerance \
  --generate.thread_pool_size=1 \
  Massachusetts
