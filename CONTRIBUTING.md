# Contributing

**Fictional patients only.** Never add or paste real patient data.

## Where things are

| | |
|---|---|
| `spec/` | the error types, traps and scoring rules |
| `data/` | the fictional patients, with a clean and a changed copy of each set |
| `src/fhir_sense_bench/planting/` | code that plants each mistake |
| `src/fhir_sense_bench/runners/` | code that runs each tool |
| `tools/` | which rules of a tool explain which mistakes |
| `results/` | what each tool reported |
| `docs/` | how it works, and the result pages |

The pages for error types, traps and results are generated. Edit `spec/` or `tools/`, then run `uv run fhir-sense-bench docs`.

## Adding a tool

1. Write a runner in `src/fhir_sense_bench/runners/` that runs the tool and returns its findings.
2. Add a file in `tools/` with its version, its command and which of its rules explain which mistakes.
3. Run it on `data/dev` first, then on the other sets, and update the pages.

Give the tool a fair chance: use the settings its makers recommend, and write down any you change.

## Adding an error type or a trap

An error type needs a published source and code that plants it. A trap is a record that looks wrong but is fine, and it needs a reason too. Existing data sets stay as they are, so that old results can still be compared. New kinds go into a new set.

## Checking your change

```
uv sync --extra cumulus
uv run fhir-sense-bench check
uv run pytest
uv run ruff check .
uv run ruff format .
```

Open a pull request when they pass.
