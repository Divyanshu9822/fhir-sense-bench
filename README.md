# fhir-sense-bench

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

**Measures how well a tool finds FHIR records that are valid but wrong.**

A record can follow the HL7® FHIR® standard perfectly and still make no sense:

| Record | Format | Meaning |
|---|---|---|
| Hemoglobin 13.2 mg/dL | Valid | 1,000 times too low: should be g/dL |
| Code for amlodipine, text "warfarin" | Valid | Two different drugs |
| "No known allergy" and "penicillin allergy" | Valid | Cannot both be true |

Mistakes like these have reached real systems. In March 2024 the inspector general of the US Department of Veterans Affairs [reported](https://www.oversight.gov/sites/default/files/oig-reports/VA/vaoig-23-01450-114.pdf) that a software error had sent out wrong medication identifiers, and that data from approximately 120,000 patients was still incorrect. It is not known whether anyone was harmed.

Until a checker is tested on known mistakes, nobody can say what it misses. This benchmark provides that test, for people who write FHIR checkers or have to choose one.

> A personal project with fictional patients only. Not for patient care. See the [disclaimer](#disclaimer).
>
> HL7 and FHIR are registered trademarks of Health Level Seven International. Their use here does not constitute endorsement by HL7. This is an independent personal project and is not affiliated with HL7.

## How it works

```mermaid
flowchart LR
    A[Fictional patients] --> B[Plant known mistakes<br>and believable traps]
    B --> C[Run a tool]
    C --> D[Compare with<br>the answer key]
    D --> E[What it found, missed<br>and wrongly flagged]
```

- **[25 error types](docs/error-types.md)** in five families, each with a published source.
- **[25 traps](docs/traps.md)**: records that look wrong but are fine.
- **[Data](docs/data.md)**: fictional patients in six sets, clean and changed copies of each.
- **[Method](docs/method.md)**: scoring, fairness rules and limits.

## Results

All six sets of data are in [`data/`](data). Mistakes found and correctly named:

| Round 1 | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
|---|---|---|---|
| [Dev](docs/results-dev.md): 25 kinds, open while fhir-sense was being written | 40 of 250 | 208 of 250 | 43 of 250 |
| [Test](docs/results-test.md): the same kinds, new patients | 40 of 250 | 208 of 250 | 41 of 250 |
| [Sealed](docs/results-sealed.md): 8 kinds, unread until the rules were finished | 0 of 80 | 0 of 80 | 0 of 80 |

| Round 2, all new patients | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
|---|---|---|---|---|
| [Test-2](docs/results-test-2.md): the same 25 kinds | 40 of 250 | 206 of 250 | 216 of 250 | 44 of 250 |
| [Follow-up](docs/results-follow-up.md): the first sealed kinds and 2 more | 0 of 100 | 0 of 100 | 68 of 100 | 10 of 100 |
| [Sealed-2](docs/results-sealed-2.md): 8 more kinds, unread until the rules of 0.2 were finished | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |

fhir-sense finds the kinds of mistakes it has a rule for, on patients it has never seen. Version 0.2 has rules for seven of the ten follow-up kinds, written after I had read them, so that row is not a blind test. The sealed rows are, and it found nothing there either time. A checker made of rules only finds what someone thought to write down.

### Read this before comparing the tools

They do different jobs. The HL7 validator checks that records follow the standard. Cumulus data metrics measures data sets for research. Neither sets out to find most of the mistakes planted here, so a low number is not a fault in them.

I wrote fhir-sense, chose the mistakes and ran the other two myself. Their makers haven't seen or approved these results. If I've set something up wrong, please open an issue and I'll correct it.

## Test a tool

You need [uv](https://docs.astral.sh/uv/), and the tool you want to test. Clone the repository and run the line for that tool:

```
uv sync
uv run fhir-sense-bench run hl7-validator data/dev --program validator_cli.jar
uv run fhir-sense-bench run cumulus data/dev --program cumulus-library
uv run fhir-sense-bench run fhir-sense data/dev --program fhir-sense
```

The Cumulus line needs `uv sync --extra cumulus` first. `uv run fhir-sense-bench docs` then updates the result pages.

## Contributing

Corrections to how a tool was run or scored are very welcome, above all from the people who make it. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to add a tool, an error type or a trap.

## Disclaimer

This is a personal project, made in my own time to learn and to share. It isn't a product, and it has no connection to any employer, hospital, vendor or standards body.

- **Not for patient care.** This is a test of software on made-up records. It isn't a medical device, and no clinician or regulator has reviewed it. Don't use it to diagnose, treat or make any decision about a patient.
- **Not a ranking.** The scores describe these versions, on this data, with these settings. They say nothing about how safe or good a tool is in a hospital.
- **No warranty.** It comes "as is", and I accept no liability for how it is used, as set out in sections 7 and 8 of the [license](LICENSE).

## License

Apache 2.0 for the code. The data contains LOINC, SNOMED CT and RxNorm codes, which keep their own terms. See [NOTICE](NOTICE).
