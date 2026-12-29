# The data

Every patient is fictional, made by [Synthea](https://github.com/synthetichealth/synthea). No real patient data is used.

## What is in each split

```
data/dev/           and the same for test, sealed, test-2, follow-up and sealed-2
  clean/            records before any change
  changed/          the same records with errors and traps planted
  answer-key.json   what was changed, where, and why
```

Records are stored as NDJSON, one file per resource type, the same layout a FHIR bulk export uses.

| Round 1 | Dev | Test | Sealed |
|---|---|---|---|
| Patients | 198 | 228 | the same 228 |
| Records | 48,505 | 56,858 | 56,900 |
| Kinds of errors | 25 | 25 | 8 |
| Errors planted | 250 | 250 | 80 |
| Traps planted | 250 | 250 | 80 |

| Round 2 | Test-2 | Follow-up | Sealed-2 |
|---|---|---|---|
| Patients | 240 | the same 240 | 320 |
| Records | 61,727 | 61,768 | 103,256 |
| Kinds of errors | 25 | 10 | 8 |
| Errors planted | 250 | 100 | 80 |
| Traps planted | 250 | 100 | 80 |

All round 2 patients are new. Follow-up holds the eight kinds from the first sealed set and two [added later](../spec/follow-up/error_types.yaml).

There are ten of every kind. The first sealed set also holds 15 ordinary results, such as two matching blood groups, so that a rare test on its own gives nothing away. The second holds 20 correct orders for the same reason. Its steps ask for the unit "tablet", but the data says "{tbl}" like every other order. The first run used "tablet", which made the validator comment on the wording of correct orders.

The steps for each sealed kind are in [`spec/sealed/error_types.yaml`](../spec/sealed/error_types.yaml). The second set is in [`spec/sealed-2/error_types.yaml`](../spec/sealed-2/error_types.yaml).

One trap in the first set, blood pressure with the lower number listed first, is how Synthea writes every blood pressure anyway, so it tests very little.

## How a change is planted

- A record is never changed twice.
- Changes are spread across patients as evenly as possible.
- New records are copied from a real one in the same chart, so they do not stand out.

## Repairs made first

The clean copy should be valid FHIR, or the benchmark would test the wrong thing. Before planting, the generator:

- removes two patient fields that only Synthea uses
- removes records with invented LOINC codes
- adds the missing unit to tablet doses
- drops links to doctors and hospitals, which are not in the data set, and keeps their names

Synthea stored a few lab panels twice. Those real duplicates are still there, 56 results in each group of patients.

About a hundred records still use an outdated name or code. Tools report these on both copies, so they do not affect the scores.

## Rebuild it

You need Java 17 or later and `synthea-with-dependencies.jar` from [Synthea 4.0.0](https://github.com/synthetichealth/synthea/releases/tag/v4.0.0).

```
scripts/generate-patients.sh synthea-with-dependencies.jar 101 700 work/synthea
uv run fhir-sense-bench build work/synthea/fhir data/dev --seed 101

scripts/generate-patients.sh synthea-with-dependencies.jar 202 700 work/synthea-test
uv run fhir-sense-bench build work/synthea-test/fhir data/test --seed 202 --patients 200 --per-group 40
uv run fhir-sense-bench build work/synthea-test/fhir data/sealed --seed 202 --patients 200 --per-group 40 --plan sealed

scripts/generate-patients.sh synthea-with-dependencies.jar 303 700 work/synthea-2
uv run fhir-sense-bench build work/synthea-2/fhir data/test-2 --seed 303 --patients 200 --per-group 40
uv run fhir-sense-bench build work/synthea-2/fhir data/follow-up --seed 303 --patients 200 --per-group 40 --plan follow-up
uv run fhir-sense-bench build work/synthea-2/fhir data/sealed-2 --seed 303 --patients 320 --per-group 40 --max-results 800 --plan sealed-2
```

The same seed gives the same files.
