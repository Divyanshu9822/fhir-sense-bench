# The data

Every patient is fictional, made by [Synthea](https://github.com/synthetichealth/synthea). No real patient data is used.

## What is in each split

```
data/dev/
  clean/            records before any change
  changed/          the same records with errors and traps planted
  answer-key.json   what was changed, where, and why
```

Records are stored as NDJSON, one file per resource type, the same layout a FHIR bulk export uses.

| | Dev |
|---|---|
| Patients | 198 |
| Records | 48,495 |
| Errors | 250, ten of each type |
| Traps | 240, ten of each type |

## How a change is planted

```mermaid
flowchart LR
    A[Synthea patients] --> B[Repair known<br>Synthea faults]
    B --> C[Choose patients]
    C --> D[Clean copy]
    C --> E[Plant one change<br>on unused records]
    E --> F{All types done?}
    F -- no --> E
    F -- yes --> G[Changed copy<br>and answer key]
```

- A record is never changed twice.
- Changes are spread across patients as evenly as possible.
- New records are copied from a real one in the same chart, so they do not stand out.

## Repairs made first

The clean copy should be valid FHIR, or the benchmark would test the wrong thing. Before planting, the generator:

- removes two patient fields that only Synthea uses
- removes records with invented LOINC codes
- adds the missing unit to tablet doses
- drops links to doctors and hospitals, which are not in the data set, and keeps their names

About a hundred records still use an outdated name or code. Tools report these on both copies, so they do not affect the scores.

## Rebuild it

You need Java 17 or later and `synthea-with-dependencies.jar` from [Synthea 4.0.0](https://github.com/synthetichealth/synthea/releases/tag/v4.0.0).

```
scripts/generate-patients.sh synthea-with-dependencies.jar 101 700 work/synthea
uv run fhir-sense-bench build work/synthea/fhir data/dev --seed 101
```

The same seed gives the same files.
