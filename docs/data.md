# The data

Every patient is fictional, made by [Synthea](https://github.com/synthetichealth/synthea). No real patient data is used.

## What is in each split

```
data/dev/           also data/test/ and data/sealed/
  clean/            records before any change
  changed/          the same records with errors and traps planted
  answer-key.json   what was changed, where, and why
```

Records are stored as NDJSON, one file per resource type, the same layout a FHIR bulk export uses.

| | Dev | Test | Sealed |
|---|---|---|---|
| Patients | 198 | 228 | the same 228 |
| Records | 48,505 | 56,858 | 56,900 |
| Kinds of errors | 25 | 25 | 8 |
| Errors planted | 250 | 250 | 80 |
| Traps planted | 250 | 250 | 80 |

There are ten of every kind. The sealed set also holds 15 ordinary results, such as two matching blood groups, so that a rare test on its own gives nothing away.

The steps for each sealed kind are in [`spec/sealed/error_types.yaml`](../spec/sealed/error_types.yaml). One of its traps, blood pressure with the lower number listed first, is how Synthea writes every blood pressure anyway, so it tests very little.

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
uv run fhir-sense-bench build work/synthea-test/fhir data/sealed --seed 202 --patients 200 --per-group 40 --sealed
```

The same seed gives the same files.
