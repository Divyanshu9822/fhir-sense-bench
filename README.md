# fhir-sense-bench

A benchmark for tools that check whether FHIR records make sense.

A record can follow the FHIR format perfectly and still be wrong:

```
Hemoglobin  13.2 mg/dL     valid FHIR, but 1,000 times too low (should be g/dL)
```

This project plants known mistakes in fictional patients, then measures which ones a tool finds and how often it raises a false alarm.

**Synthetic data only. Not for patient care.**

## Status

The specification is ready for review. The data set and results are not built yet.
