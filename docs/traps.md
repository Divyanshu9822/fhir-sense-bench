<!-- Generated from spec/ by `fhir-sense-bench docs`. -->

# Traps

These look wrong but are fine. Flagging one is a false alarm.

| Trap | Example | Looks like |
|---|---|---|
| Generic code with a brand name in the text<br>`brand-name-text` | Code amlodipine, text "Norvasc 5 mg". | `drug-code-text-mismatch` |
| Common abbreviation in the drug text<br>`drug-abbreviation` | Code aspirin, text "ASA 81 mg". | `drug-code-text-mismatch` |
| Everyday lab name instead of the official one<br>`lab-short-name` | Code potassium, text "K+". | `lab-code-text-mismatch` |
| Glucose in mmol/L with the matching lab code<br>`glucose-by-moles` | Glucose 5.3 mmol/L in a patient usually reported in mg/dL. | `unit-wrong-kind`, `lab-tenfold-low` |
| Test that has no real unit<br>`unitless-test` | INR 1.1 with unit "1". | `unit-missing` |
| Weight in pounds, labelled correctly<br>`weight-in-pounds` | 159 lb after visits recorded as 72 kg. | `pounds-as-kilograms` |
| Extreme result that happens in serious illness<br>`severe-but-real-lab` | Platelets 18, glucose 560 mg/dL, potassium 6.8 mmol/L. | `lab-tenfold-high`, `lab-tenfold-low` |
| Real tenfold rise in a test that can do this<br>`acute-tenfold-rise` | ALT from 25 to 2,400 U/L in acute liver injury. | `lab-tenfold-high` |
| Large weight loss across several visits<br>`large-real-weight-loss` | 160 kg down to 85 kg over two years. | `weight-digit-error`, `pounds-as-kilograms` |
| Teenage growth spurt<br>`growth-spurt` | A 13-year-old grows 12 cm in a year. | `adult-height-jump`, `bmi-mismatch` |
| BMI rounded or taken from rounded height<br>`rounded-bmi` | BMI 28 where the exact figure is 28.3. | `bmi-mismatch` |
| Dose field in mg, dose text in tablets<br>`dose-in-milligrams` | 10 mg in the field, "2 tablets of 5 mg" in the text. | `dose-text-mismatch` |
| Old strength stopped, new strength active<br>`strength-change` | Amlodipine 5 mg stopped the day 10 mg starts. | `drug-active-and-stopped` |
| "No known drug allergy" beside a food allergy<br>`no-drug-allergy-with-food-allergy` | No drug allergy, peanut allergy. | `no-known-allergy-conflict` |
| Pregnancy where birth sex is female and gender is male<br>`pregnancy-administrative-gender` | A transgender man who is pregnant. | `sex-condition-conflict` |
| Test repeated later with the same value<br>`repeat-test-same-value` | Sodium 140 at 08:00 and again at 14:00. | `duplicate-result` |
| Corrected version of an earlier result<br>`corrected-result` | Two entries for one sample, the later one marked corrected. | `duplicate-result` |
| Twins living at the same address<br>`twins` | Same surname, birth date and phone, different first names. | `duplicate-patient` |
| Result issued weeks after collection<br>`late-final-report` | A culture collected on 2 March, issued on 14 April. | `issued-before-collected` |
| Result recorded after death for a proper reason<br>`autopsy-result` | Cause of death certified three days later. | `order-after-death` |
| Hemoglobin in g/L<br>`hemoglobin-per-litre` | 132 g/L in a patient usually reported in g/dL. | `unit-wrong-scale`, `lab-tenfold-high` |
| Same short illness in different years<br>`recurring-illness` | Ear infection in 2021 and again in 2023, both resolved. | `duplicate-problem` |
| Prenatal scan stored in the baby's record<br>`prenatal-record` | Fetal ultrasound dated four months before birth. | `event-before-birth` |
| Order with a start date a few months ahead<br>`planned-order` | A yearly injection due next spring. | `far-future-date` |
| Same diagnosis written at two visits<br>`diagnosis-at-each-visit` | Hypertension as the visit diagnosis in March and again in June. | `duplicate-problem` |
