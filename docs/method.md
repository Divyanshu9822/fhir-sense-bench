# How the benchmark works

## The idea

Every patient exists twice: once clean, once with known changes. A tool checks both copies, and only what it says about the changes counts.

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

The same author wrote this benchmark and one of the tools it tests. These rules limit the bias:

```mermaid
flowchart LR
    A[Spec and scoring<br>written first] --> B[Dev split<br>open while writing rules]
    B --> F[Rules frozen]
    F --> C[Test split<br>new patients]
    C --> D[Sealed split<br>unseen error types]
```

- The spec and scoring were fixed before the checker was built. A rough trial of a few rules came earlier, to see whether the idea was workable, so the open error types are not a blind test.
- The sealed error types were written separately, and the rule author has not read them. Their fingerprint is in `spec/sealed.sha256`, so any later change would show.
- What counts as the right reason is written down for each tool in `tools/`, so anyone can disagree with it.
- Every tool's misses and false alarms are published, including ours.

## Limits

- Fictional patients are tidier than real ones. Results show what a tool can detect, not how it performs in a hospital.
- The mistakes are planted evenly. Their numbers say nothing about how common they are.
- The dev data was open while its rules were written, so dev scores show what a tool covers, not how good it is.
- The traps have not been reviewed by a clinician.
