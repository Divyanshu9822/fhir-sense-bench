# How the benchmark works

Every patient exists twice as HL7® FHIR® records: once clean, once with known changes. A tool checks both copies, and only what it says about the changes counts.

```mermaid
flowchart LR
    S[Fictional patients<br>from Synthea] --> C[Clean copy]
    S --> G[Generator]
    E[Error types] --> G
    T[Traps] --> G
    G --> P[Changed copy]
    G --> K[Answer key]
    C --> X[Tool being tested]
    P --> X
    X --> R[Scoring]
    K --> R
    R --> O[Results]
```

Comparing the two copies removes complaints a tool makes about every record, such as style advice.

## What gets measured

| Measure | Question it answers |
|---|---|
| Flagged | Did the tool notice the changed record? |
| Explained | Did it give the right reason? |
| Traps flagged | Did it raise an alarm about something believable? |
| Untouched records | Did it complain about records nobody changed? |

Each percentage comes with a 95% range, because 18 out of 20 is not as certain as 180 out of 200. There is no single overall score, since it would hide what a tool never checks.

## Keeping it fair

The same author wrote this benchmark and one of the tools it tests. To limit the bias:

- The spec and scoring were fixed before the checker was built. A rough trial of a few rules came earlier, to see whether the idea was workable, so the open error types are not a blind test.
- The first sealed error types were kept closed while the rules were written. They were opened only after the rules of fhir-sense 0.1.0 were finished (commit `57e4dbc`). Their fingerprint in `spec/sealed/sealed.sha256` was committed before the first rule, so a later change would show.
- In round 1, the rules were tuned on the dev data only, and were not changed after the test and sealed data were scored.
- Round 2 tests fhir-sense 0.2.0. Its new rules were written after reading the first sealed kinds and after a run on dummy patients from public test systems. They were finished (commit `5d8c2b8`) before the second sealed file was opened, and were not changed after scoring.
- The second sealed file has a fingerprint too, committed just before it was read.
- The round 1 results stay as they were.
- What counts as the right reason is written down for each tool in `tools/`, so anyone can disagree with it.
- The other tools ran with the versions and commands listed on each results page, and otherwise with their defaults. Their makers were not involved.
- Every tool's misses and false alarms are published, including ours.

## Limits

- Fictional patients are tidier than real ones. Results show what a tool can detect, not how it performs in a hospital.
- The mistakes are planted evenly. Their numbers say nothing about how common they are.
- The dev data was open while its rules were written, so dev scores show what a tool covers, not how good it is.
- The test data has new patients, but the same code planted its mistakes. It shows that the rules work on other people, not on mistakes made in another way.
- Now that both sealed sets are public, they can't be used for a blind test again.
- No clinician has reviewed the mistakes, the traps or the severity levels.
- The sources show that a kind of mistake happens. Their authors have not reviewed this benchmark, and the examples here are made up.
