# fhir-sense-bench

**Measures how well a tool finds FHIR records that are valid but wrong.**

A record can follow the HL7® FHIR® standard perfectly and still make no sense:

| Record | Format | Meaning |
|---|---|---|
| Hemoglobin 13.2 mg/dL | Valid | 1,000 times too low: should be g/dL |
| Code for amlodipine, text "warfarin" | Valid | Two different drugs |
| "No known allergy" and "penicillin allergy" | Valid | Cannot both be true |

Mistakes like these have reached real systems. In March 2024 the inspector general of the US Department of Veterans Affairs [reported](https://www.oversight.gov/sites/default/files/oig-reports/VA/vaoig-23-01450-114.pdf) that a software error had sent out wrong medication identifiers, and that data from approximately 120,000 patients was still incorrect. It is not known whether anyone was harmed.

Until a checker is tested on known mistakes, nobody can say what it misses. This benchmark provides that test.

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
- **[Data](docs/data.md)**: 426 fictional patients in two groups, clean and changed copies of each.
- **[Method](docs/method.md)**: scoring, fairness rules and limits.

## Results

Three sets of data, all in [`data/`](data):

- [Dev](docs/results-dev.md): open while fhir-sense was being written.
- [Test](docs/results-test.md): new patients, same 25 kinds of mistakes. Generated after the rules were finished.
- [Sealed](docs/results-sealed.md): eight more kinds of mistakes, kept unread until the rules were finished.

Mistakes found and correctly named:

| Data | Cumulus data metrics | fhir-sense | HL7 validator |
|---|---|---|---|
| Dev | 40 of 250 | 208 of 250 | 43 of 250 |
| Test | 40 of 250 | 208 of 250 | 41 of 250 |
| Sealed | 0 of 80 | 0 of 80 | 0 of 80 |

fhir-sense finds the kinds of mistakes it was written for, on patients it has never seen. It found none of the sealed kinds, because it has no rules for them. A checker made of rules only finds what someone thought to write down.

### Read this before comparing the tools

They do different jobs. The HL7 validator checks that records follow the standard. Cumulus data metrics measures data sets for research. Neither sets out to find most of the mistakes planted here, so a low number is not a fault in them.

I wrote fhir-sense, chose the mistakes and ran the other two myself. Their makers haven't seen or approved these results. If I've set something up wrong, please open an issue and I'll correct it.

## Test a tool

```
uv run fhir-sense-bench run hl7-validator data/dev --program validator_cli.jar
uv run fhir-sense-bench run cumulus data/dev --program cumulus-library
uv run fhir-sense-bench run fhir-sense data/dev --program fhir-sense
uv run fhir-sense-bench docs
```

To add another tool, write a runner in `src/fhir_sense_bench/runners/` that returns findings, and a file in `tools/` that says which of its rules explain which errors.

## Work on it

```
uv sync --extra cumulus
uv run fhir-sense-bench check
uv run pytest
```

The pages for error types, traps and results are generated. Edit `spec/` or `tools/`, then run `uv run fhir-sense-bench docs`.

## Disclaimer

This is a personal project, made in my own time to learn and to share. It isn't a product, and it has no connection to any employer, hospital, vendor or standards body.

- **Not for patient care.** This is a test of software on made-up records. It isn't a medical device, and no clinician or regulator has reviewed it. Don't use it to diagnose, treat or make any decision about a patient.
- **Not a ranking.** The scores describe these versions, on this data, with these settings. They say nothing about how safe or good a tool is in a hospital.
- **No warranty.** It comes "as is", and I accept no liability for how it is used, as set out in sections 7 and 8 of the [license](LICENSE).

## License

Apache 2.0 for the code. The data contains LOINC, SNOMED CT and RxNorm codes, which keep their own terms. See [NOTICE](NOTICE).
