<!-- Generated from results/ by `fhir-sense-bench docs`. -->

# Results: sealed-2 data

**Found** means the tool reported the planted problem and named it correctly.
**Noticed** means it complained about the record for another reason.

Eight kinds of mistakes that the author of fhir-sense had not read until the rules of
0.2.0 were finished. They are described in
[the sealed file](../spec/sealed-2/error_types.yaml).

The tools do different jobs, and only fhir-sense was written to find these mistakes. A low
number for another tool is not a fault in it. The author of fhir-sense ran all of them, and
the makers of the others have not reviewed the results.

## By severity

| Severity | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| High | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) |
| Medium | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) | 0 of 40, 0% (0% to 9%) |

The brackets hold the 95% range.

## By error type

### Codes and their text

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Look-alike medicine chosen, so the drug does not fit the reason for the order | No check | No check | No check | No check |
| Glucose taken two hours after a sugar drink stored as a fasting glucose | No check | No check | No check | No check |

### Units and scale

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Once-a-week medicine ordered with a period of one day | No check | No check | No check | No check |

### The patient's own history

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Patient recorded as never having smoked after years as a smoker | No check | No check | No check | No check |

### Contradictions between facts

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Drug allergy still active after a supervised test showed that the drug is safe | No check | No check | No check | No check |
| Type 1 and type 2 diabetes both active in one patient | No check | No check | No check | No check |

### Duplicates and timing

| Error | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| Lab result filed under one patient but taken at another patient's visit | No check | No check | No check | No check |
| Day and month swapped in the date of a result | No check | No check | No check | No check |

## False alarms

Lower is better.

| Believable record | Cumulus data metrics | fhir-sense 0.1 | fhir-sense 0.2 | HL7 validator |
| --- | --- | --- | --- | --- |
| All traps | 0 of 80, 0% (0% to 5%) | 0 of 80, 0% (0% to 5%) | 0 of 80, 0% (0% to 5%) | 0 of 80, 0% (0% to 5%) |
| Untouched records | 0 of 102,502 | 0 of 102,502 | 0 of 102,502 | 1 of 102,502 |

No tool flagged the other 8 kinds.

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
