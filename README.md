# fhir-sense-bench

**Measures how well a tool finds FHIR records that are valid but wrong.**

A record can follow the FHIR format perfectly and still make no sense:

| Record | Format | Meaning |
|---|---|---|
| Hemoglobin 13.2 mg/dL | Valid | 1,000 times too low: should be g/dL |
| Code for amlodipine, text "warfarin" | Valid | Two different drugs |
| "No known allergy" and "penicillin allergy" | Valid | Cannot both be true |

Mistakes like these reach real patients' records. After a software error at the US Department of Veterans Affairs, wrong drug codes left [nearly 120,000 patients' data inaccurate](https://www.oversight.gov/sites/default/files/oig-reports/VA/vaoig-23-01450-114.pdf).

Until a checker is tested on known mistakes, nobody can say what it misses. This benchmark provides that test.

> Synthetic data only. Not for patient care.

## How it works

```mermaid
flowchart LR
    A[Fictional patients] --> B[Plant known mistakes<br>and believable traps]
    B --> C[Run a tool]
    C --> D[Compare with<br>the answer key]
    D --> E[What it found, missed<br>and wrongly flagged]
```

- **[25 error types](docs/error-types.md)** in five families, each with a published source.
- **[24 traps](docs/traps.md)**: records that look wrong but are fine.
- **[Method](docs/method.md)**: scoring, fairness rules and limits.

## Status

| Part | State |
|---|---|
| Error types, traps and scoring | Ready |
| Patient data and answer key | Next |
| Results for existing tools | Planned |

## Work on it

```
uv sync
uv run fhir-sense-bench check
uv run pytest
```

The pages for error types and traps are generated. Edit `spec/`, then run `uv run fhir-sense-bench docs`.

## License

Apache 2.0
