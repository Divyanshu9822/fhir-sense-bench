<!-- Generated from results/ by `fhir-sense-bench docs`. -->

# Results: test-2 data

**Found** means the tool reported the planted problem and named it correctly.
**Noticed** means it complained about the record for another reason.

More new patients with the 25 open kinds of mistakes. They were generated separately, and
the rules of fhir-sense 0.2.0 were not changed after seeing them.

The tools do different jobs, and only fhir-sense was written to find these mistakes. A low
number for another tool is not a fault in it. The author of fhir-sense ran all of them, and
the makers of the others have not reviewed the results.

## By severity

| Severity | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| High | 10 of 140, 7% (4% to 13%) | 126 of 140, 90% (84% to 94%) | 136 of 140, 97% (93% to 99%) | 16 of 140, 11% (7% to 18%) |
| Medium | 30 of 80, 38% (28% to 48%) | 60 of 80, 75% (65% to 83%) | 60 of 80, 75% (65% to 83%) | 18 of 80, 22% (15% to 33%) |
| Low | 0 of 30, 0% (0% to 11%) | 20 of 30, 67% (49% to 81%) | 20 of 30, 67% (49% to 81%) | 10 of 30, 33% (19% to 51%) |

The brackets hold the 95% range.

## By error type

### Codes and their text

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Drug code and drug text name different medicines | No check | 10 of 10 | 10 of 10 | No check |
| Lab code and lab text name different tests | No check | 10 of 10 | 10 of 10 | 6 of 10 |
| Allergy recorded as text without a code | 10 of 10 | No check | No check | 10 of 10 |

### Units and scale

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Numeric result without a unit | No check | No check | No check | 8 of 10 |
| Unit measures a different kind of quantity than the test | No check | No check | 10 of 10 | 10 of 10 |
| Right kind of unit, wrong scale | No check | 10 of 10 | 10 of 10 | No check |
| Weight in pounds labelled kg | No check | 6 of 10 | 6 of 10 | No check |

### The patient's own history

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Lab result ten times too high | No check | 10 of 10 | 10 of 10 | No check |
| Lab result ten times too low | No check | 10 of 10 | 10 of 10 | No check |
| Weight with a misplaced decimal point | No check | 10 of 10 | 10 of 10 | No check |
| Adult height changes by more than 20 cm between visits | No check | 10 of 10 | 10 of 10 | No check |

### Contradictions between facts

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Height and weight entered in each other's place | No check | 10 of 10 | 10 of 10 | No check |
| BMI does not follow from height and weight | No check | 10 of 10 | 10 of 10 | No check |
| Dose field and dose text disagree | No check | 10 of 10 | 10 of 10 | No check, 7 noticed |
| Same prescription both active and stopped | No check | 10 of 10 | 10 of 10 | No check |
| "No known allergy" beside a real allergy | No check | 10 of 10 | 10 of 10 | No check |
| Condition does not fit the recorded sex | No check | 10 of 10 | 10 of 10 | No check |
| Problem marked active with an end date | No check | No check | No check | 10 of 10 |

### Duplicates and timing

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Same result stored twice under different ids | No check | 10 of 10 | 10 of 10 | No check |
| Same active problem on the problem list twice | No check | 10 of 10 | 10 of 10 | No check, 10 noticed |
| One person registered as two patients | No check | 10 of 10 | 10 of 10 | No check |
| Result issued before the sample was taken | No check | 10 of 10 | 10 of 10 | No check |
| Event dated before the patient was born | 10 of 10 | 10 of 10 | 10 of 10 | No check |
| Prescription written after the patient died | 10 of 10 | 10 of 10 | 10 of 10 | No check |
| Result dated far in the future | 10 of 10 | 10 of 10 | 10 of 10 | No check |

## False alarms

Lower is better.

| Believable record | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Prenatal scan stored in the baby's record | 10 of 10 | 0 of 10 | 0 of 10 | 0 of 10 |
| All traps | 10 of 250, 4% (2% to 7%) | 0 of 250, 0% (0% to 2%) | 0 of 250, 0% (0% to 2%) | 0 of 250, 0% (0% to 2%) |
| Untouched records | 0 of 59,685 | 0 of 59,685 | 0 of 59,685 | 0 of 59,685 |

No tool flagged the other 24 kinds.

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
