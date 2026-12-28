"""Codes and names the generator plants. Displays follow the wording Synthea uses."""

COMMON_DRUGS = {
    "314076": "lisinopril 10 MG Oral Tablet",
    "308136": "amLODIPine 2.5 MG Oral Tablet",
    "310798": "Hydrochlorothiazide 25 MG Oral Tablet",
    "314231": "Simvastatin 10 MG Oral Tablet",
    "855332": "warfarin sodium 5 MG Oral Tablet",
    "313988": "Furosemide 40 MG Oral Tablet",
    "309362": "Clopidogrel 75 MG Oral Tablet",
    "200033": "carvedilol 25 MG Oral Tablet",
    "310965": "Ibuprofen 200 MG Oral Tablet",
}

COMMON_LABS = {
    "2823-3": "Potassium [Moles/volume] in Serum or Plasma",
    "2951-2": "Sodium [Moles/volume] in Serum or Plasma",
    "2160-0": "Creatinine [Mass/volume] in Serum or Plasma",
    "2345-7": "Glucose [Mass/volume] in Serum or Plasma",
    "1751-7": "Albumin [Mass/volume] in Serum or Plasma",
    "718-7": "Hemoglobin [Mass/volume] in Blood",
    "777-3": "Platelets [#/volume] in Blood by Automated count",
    "17861-6": "Calcium [Mass/volume] in Serum or Plasma",
}

BRANDS = {
    "amlodipine": "Norvasc",
    "simvastatin": "Zocor",
    "lisinopril": "Zestril",
    "clopidogrel": "Plavix",
    "furosemide": "Lasix",
    "warfarin": "Coumadin",
    "ibuprofen": "Advil",
    "naproxen": "Aleve",
    "alendronic": "Fosamax",
    "acetaminophen": "Tylenol",
    "cisplatin": "Platinol",
    "paclitaxel": "Taxol",
}

DRUG_ABBREVIATIONS = {
    "hydrochlorothiazide": "HCTZ",
    "acetaminophen": "APAP",
    "aspirin": "ASA",
    "nitroglycerin": "NTG",
    "epinephrine": "Epi",
    "methotrexate": "MTX",
}

LAB_SHORT_NAMES = {
    "2823-3": "K+",
    "6298-4": "K+",
    "2951-2": "Na",
    "2947-0": "Na",
    "2160-0": "Creat",
    "38483-4": "Creat",
    "718-7": "Hgb",
    "4544-3": "Hct",
    "777-3": "Plt",
    "6690-2": "WBC",
    "4548-4": "A1c",
}

STRENGTHS = {
    "314076": ("314077", "lisinopril 20 MG Oral Tablet"),
    "308136": ("197361", "amlodipine 5 MG Oral Tablet"),
    "314231": ("312961", "Simvastatin 20 MG Oral Tablet"),
}

# The body holds these within narrow limits, so a tenfold result cannot be real.
TIGHTLY_CONTROLLED = {
    "2823-3",
    "6298-4",
    "2951-2",
    "2947-0",
    "2075-0",
    "2069-3",
    "17861-6",
    "49765-1",
    "20565-8",
    "2028-9",
    "718-7",
    "4544-3",
    "787-2",
    "1751-7",
    "2885-2",
}

SEVERE_RESULTS = {
    "2823-3": 6.8,
    "6298-4": 6.8,
    "2951-2": 118,
    "2947-0": 118,
    "2345-7": 560,
    "2339-0": 560,
    "777-3": 18,
}

NO_KNOWN_ALLERGY = ("716186003", "No known allergy (situation)")
NO_KNOWN_DRUG_ALLERGY = ("409137002", "No known drug allergy (situation)")
PREGNANCY = ("72892002", "Normal pregnancy (finding)")
PROSTATE_ENLARGEMENT = ("266569009", "Benign prostatic hyperplasia (disorder)")
