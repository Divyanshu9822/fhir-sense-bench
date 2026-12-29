<!-- Generated from results/ by `fhir-sense-bench docs`. -->

# Results: sealed data

**Found** means the tool reported the planted problem and named it correctly.
**Noticed** means it complained about the record for another reason.

Eight kinds of mistakes that the author of fhir-sense had not read until its rules were
finished. They are described in [the sealed file](../spec/sealed/error_types.yaml).

The tools do different jobs, and only fhir-sense was written to find these mistakes. A low
number for another tool is not a fault in it. The author of fhir-sense ran all of them, and
the makers of the others have not reviewed the results.

## By severity

| Severity | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
| --- | --- | --- | --- |
| High | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) |
| Medium | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) |

The brackets hold the 95% range.

## By error type

### Codes and their text

| Error | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
| --- | --- | --- | --- |
| Result marked final but its text says the value is still to come | No check | No check | No check, 10 noticed |
| Past stroke recorded with the new-stroke code at a routine visit | No check | No check | No check |

### Units and scale

| Error | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
| --- | --- | --- | --- |
| Liquid medicine dose in teaspoons where millilitres were meant | No check | No check | No check |

### The patient's own history

| Error | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
| --- | --- | --- | --- |
| Blood group differs from the patient's earlier result | No check | No check | No check |
| Child's weight copied from an earlier visit instead of measured | No check | No check | No check |

### Contradictions between facts

| Error | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
| --- | --- | --- | --- |
| Lower blood pressure number is higher than the upper one | No check | No check | No check |
| One part of a lab panel is larger than its total | No check | No check | No check |

### Duplicates and timing

| Error | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
| --- | --- | --- | --- |
| Patient admitted to two hospitals at the same time | No check | No check | No check |

## False alarms

Lower is better.

| Believable record | Cumulus data metrics | fhir-sense 0.1 | HL7 validator |
| --- | --- | --- | --- |
| Unfinished result that says so in its status | 0 of 10 | 0 of 10 | 10 of 10 |
| All traps | 0 of 80, 0% (0% to 5%) | 0 of 80, 0% (0% to 5%) | 10 of 80, 12% (7% to 22%) |
| Untouched records | 0 of 56,527 | 0 of 56,527 | 0 of 56,527 |

No tool flagged the other 7 kinds.

## Tools

**[Cumulus data metrics](https://github.com/smart-on-fhir/cumulus-library-data-metrics)**, 10.0.1 (cumulus-library 6.3.12). Measures the quality of a whole data set for research.

```
cumulus-library build --db-type duckdb --load-ndjson-dir DIR --target data_metrics
```

**[fhir-sense 0.1](https://github.com/Divyanshu9822/fhir-sense)**, 0.1.0. Finds valid records that make no sense. Written by the author of this benchmark.

```
fhir-sense check DIR --as-of 2026-12-01 --json OUT
```

**[HL7 validator](https://github.com/hapifhir/org.hl7.fhir.core)**, 7.0.11 with US Core 7.0.0. Checks that a record follows the HL7 FHIR standard and US Core.

```
java -jar validator_cli.jar FILES -version 4.0.1 -ig hl7.fhir.us.core#7.0.0 -output OUT
```
