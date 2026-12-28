<!-- Generated from spec/ by `fhir-sense-bench docs`. -->

# Error types

## Codes and their text

| Error | Example | Severity | Needs to see | Source |
|---|---|---|---|---|
| Drug code and drug text name different medicines<br>`drug-code-text-mismatch` | The code means amlodipine, the text says warfarin. | high | A code table | [va-oig-2024](https://www.oversight.gov/sites/default/files/oig-reports/VA/vaoig-23-01450-114.pdf) |
| Lab code and lab text name different tests<br>`lab-code-text-mismatch` | The code means potassium, the text says albumin. | high | A code table | [loinc-mismapping-2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC9846663) |
| Allergy recorded as text without a code<br>`allergy-text-only` | "penicillin - rash" with no code, so alerts cannot use it. | medium | One record | [allergy-free-text-2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC7704710) |

## Units and scale

| Error | Example | Severity | Needs to see | Source |
|---|---|---|---|---|
| Numeric result without a unit<br>`unit-missing` | Carbon dioxide 21.7, no unit. | medium | One record | [n3c-units-2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9196692) |
| Unit measures a different kind of quantity than the test<br>`unit-wrong-kind` | Glucose by mass, 95 mmol/L. | high | A code table | [lab-exchange-2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3243154) |
| Right kind of unit, wrong scale<br>`unit-wrong-scale` | Hemoglobin 13.2 mg/dL instead of g/dL. | high | A code table | [lab-exchange-2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3243154) |
| Weight in pounds labelled kg<br>`pounds-as-kilograms` | A toddler of 25 lb recorded as 25 kg. | high | One patient's records | [psnet-weight](https://psnet.ahrq.gov/web-mm/weighty-mistake) |

## The patient's own history

| Error | Example | Severity | Needs to see | Source |
|---|---|---|---|---|
| Lab result ten times too high<br>`lab-tenfold-high` | Potassium 40.8 mmol/L after years near 4. | high | One patient's records | [rule-based-dq-2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6692115) |
| Lab result ten times too low<br>`lab-tenfold-low` | Sodium 14 mmol/L after years near 140. | high | One patient's records | [rule-based-dq-2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6692115) |
| Weight with a misplaced decimal point<br>`weight-digit-error` | Adult weight 9.56 kg, usually 95.6 kg. | high | One patient's records | [pcornet-growth-2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9629892) |
| Adult height changes by more than 20 cm between visits<br>`adult-height-jump` | 168 cm, then 138 cm a year later. | low | One patient's records | [kahn-2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5051581) |

## Contradictions between facts

| Error | Example | Severity | Needs to see | Source |
|---|---|---|---|---|
| Height and weight entered in each other's place<br>`height-weight-swapped` | Height 85 cm and weight 168 kg. | high | One patient's records | [pcornet-growth-2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9629892) |
| BMI does not follow from height and weight<br>`bmi-mismatch` | BMI 20.8 beside 184.5 cm and 102.5 kg. | medium | One patient's records | [kahn-2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5051581) |
| Dose field and dose text disagree<br>`dose-text-mismatch` | The field says 40 tablets, the text says 1. | high | One record | [eprescription-text-2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2995649) |
| Same prescription both active and stopped<br>`drug-active-and-stopped` | The same order date and strength, once active and once stopped. | high | One patient's records | [va-oig-2024](https://www.oversight.gov/sites/default/files/oig-reports/VA/vaoig-23-01450-114.pdf) |
| "No known allergy" beside a real allergy<br>`no-known-allergy-conflict` | Both entries are active. | high | One patient's records | [allergy-free-text-2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC7704710) |
| Condition does not fit the recorded sex<br>`sex-condition-conflict` | Pregnancy in a patient whose birth sex is male. | medium | One patient's records | [sex-conditions-2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11631140) |
| Problem marked active with an end date<br>`active-but-resolved` | Active hypertension that ended in 2020. | low | One record | [smart-ccda-2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4215060) |

## Duplicates and timing

| Error | Example | Severity | Needs to see | Source |
|---|---|---|---|---|
| Same result stored twice under different ids<br>`duplicate-result` | One platelet count, same moment, two records. | medium | One patient's records | [kahn-2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5051581) |
| Same active problem on the problem list twice<br>`duplicate-problem` | Two active problem list entries for diabetes. | low | One patient's records | [problem-list-2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7481031) |
| One person registered as two patients<br>`duplicate-patient` | Same name, birth date, address and phone. | high | All patients | [patient-matching-2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4832129) |
| Result issued before the sample was taken<br>`issued-before-collected` | Issued in 2018, collected in 2019. | medium | One record | [rule-based-dq-2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6692115) |
| Event dated before the patient was born<br>`event-before-birth` | Potassium result in 1973, born in 1976. | medium | One patient's records | [rule-based-dq-2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6692115) |
| Prescription written after the patient died<br>`order-after-death` | Prescribed in 2025, died in 2024. | high | One patient's records | [decedents-2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11521374) |
| Result dated far in the future<br>`far-future-date` | A blood count from 2099. | medium | One record | [kahn-2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5051581) |
