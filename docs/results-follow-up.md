<!-- Generated from results/ by `fhir-sense-bench docs`. -->

# Results: follow-up data

**Found** means the tool reported the planted problem and named it correctly.
**Noticed** means it complained about the record for another reason.

The eight kinds from the first sealed set and two new ones, planted in new patients.
fhir-sense 0.2.0 has rules written for seven of these ten, so this is not a blind test.
It shows whether those rules work on other people and other lab tests.

The tools do different jobs, and only fhir-sense was written to find these mistakes. A low
number for another tool is not a fault in it. The author of fhir-sense ran all of them, and
the makers of the others have not reviewed the results.

## By severity

| Severity | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| High | 0 of 60, 0% (0% to 6%) | 0 of 60, 0% (0% to 6%) | 38 of 60, 63% (51% to 74%) | 10 of 60, 17% (9% to 28%) |
| Medium | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) | 30 of 40, 75% (60% to 86%) | 0 of 40, 0% (0% to 9%) |

The brackets hold the 95% range.

## By error type

### Codes and their text

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Result marked final but its text says the value is still to come | No check | No check | 10 of 10 | No check, 9 noticed |
| Past stroke recorded with the new-stroke code at a routine visit | No check | No check | No check | No check |

### Units and scale

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Liquid medicine dose in teaspoons where millilitres were meant | No check | No check | No check | No check |
| Every result of a test has the same wrong scale | No check | 0 of 10 | 10 of 10 | No check |
| Unit of mass on a test measured in moles | No check | No check | 10 of 10 | 10 of 10 |

### The patient's own history

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Blood group differs from the patient's earlier result | No check | No check | 8 of 10 | No check |
| Child's weight copied from an earlier visit instead of measured | No check | No check | No check | No check |

### Contradictions between facts

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Lower blood pressure number is higher than the upper one | No check | No check | 10 of 10 | No check |
| One part of a lab panel is larger than its total | No check | No check | 10 of 10 | No check |

### Duplicates and timing

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Patient admitted to two hospitals at the same time | No check | No check | 10 of 10 | No check |

## False alarms

Lower is better.

| Believable record | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Unfinished result that says so in its status | 0 of 10 | 0 of 10 | 0 of 10 | 10 of 10 |
| All traps | 0 of 100, 0% (0% to 4%) | 0 of 100, 0% (0% to 4%) | 0 of 100, 0% (0% to 4%) | 10 of 100, 10% (6% to 17%) |
| Untouched records | 0 of 61,220 | 0 of 61,220 | 0 of 61,220 | 0 of 61,220 |

No tool flagged the other 9 kinds.

## Tools

**[Cumulus data metrics](https://github.com/smart-on-fhir/cumulus-library-data-metrics)**, 10.0.1 (cumulus-library 6.3.12). Measures the quality of a whole data set for research.

```
cumulus-library build --db-type duckdb --load-ndjson-dir DIR --target data_metrics
```

**[fhir-sense 0.1](https://github.com/Divyanshu9822/fhir-sense)**, 0.1.0. Finds valid records that make no sense. Written by the author of this benchmark.

```
fhir-sense check DIR --as-of 2026-12-01 --json OUT
```

**[fhir-sense 0.2](https://github.com/Divyanshu9822/fhir-sense)**, 0.2.0. Finds valid records that make no sense. Written by the author of this benchmark.

```
fhir-sense check DIR --as-of 2026-12-01 --json OUT
```

**[HL7 validator](https://github.com/hapifhir/org.hl7.fhir.core)**, 7.0.11 with US Core 7.0.0. Checks that a record follows the HL7 FHIR standard and US Core.

```
java -jar validator_cli.jar FILES -version 4.0.1 -ig hl7.fhir.us.core#7.0.0 -output OUT
```
