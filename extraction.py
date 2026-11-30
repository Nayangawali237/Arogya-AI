import re
from typing import Dict, List, Any
from app.preprocessing import segment_sentences, clean_text

# Common clinical symptom terms for entity recognition
SYMPTOM_LEXICON = {
    "fever", "high-grade fever", "cough", "productive cough", "dry cough",
    "dizziness", "fatigue", "polydipsia", "polyuria", "chest pain", "shortness of breath",
    "dyspnea", "wheezing", "crackles", "nausea", "vomiting", "diarrhea",
    "abdominal cramps", "abdominal pain", "headache", "chills", "weakness",
    "sore throat", "loss of appetite", "sweating", "dehydration"
}

# Common diagnostic terms/conditions
CONDITION_LEXICON = {
    "diabetes", "diabetes mellitus", "type 2 diabetes", "hypertension", "pneumonia",
    "bacterial pneumonia", "gastroenteritis", "asthma", "bronchitis", "copd",
    "hypoglycemia", "hyperglycemia", "anemia", "gastritis", "urinary tract infection",
    "uti", "migraine", "tuberculosis", "leukocytosis", "hypokalemia"
}

# Common medicine forms
MED_PREFIXES = r"\b(?:tab(?:let)?|cap(?:sule)?|inj(?:ection)?|syp(?:rup)?|susp(?:ension)?|inhaler|sachet|ointment|drops)\b"

# Regex for common dosage forms: e.g., 500 mg, 1.5 g, 40mg, 1 sachet, 2 puffs
DOSAGE_PATTERN = r"\b(\d+(?:\.\d+)?\s*(?:mg|g|mcg|ml|iu|puffs?|sachets?))\b"

# Regex for frequency instructions
FREQ_PATTERN = r"\b(?:once daily|twice daily|thrice daily|every \d+ hours?|at bedtime|in the morning|before (?:food|breakfast|meals)|after (?:food|meals)|as needed|sos|bd|tds|od|qid|prn)\b"


def extract_patient_info(text: str) -> Dict[str, str]:
    """Extracts demographic details such as patient name, age, gender, date."""
    info = {}

    # Check explicit 'Patient Name:' first
    name_match = re.search(r"(?:Patient\s*Name|Pt\s*Name)[\s:]+([A-Za-z\s\.]+?)(?:\||\n|,|Age|Gender|\-|$)", text, re.IGNORECASE)
    if not name_match:
        name_match = re.search(r"\bPatient[\s:]+([A-Za-z\s\.]+?)(?:\||\n|,|Age|Gender|\-|$)", text, re.IGNORECASE)

    if name_match:
        name = name_match.group(1).strip(" .|-")
        if len(name) > 1 and not any(w in name.lower() for w in ["discharge", "summary", "presented", "examination", "report", "clinical", "hospital"]):
            info["name"] = name

    age_match = re.search(r"\bAge[\s:]+(\d{1,3})\s*(?:Yrs?|Years?|yo)?\b", text, re.IGNORECASE)
    if age_match:
        info["age"] = age_match.group(1) + " Years"

    gender_match = re.search(r"\bGender[\s:]+(Male|Female|Other|M|F)\b", text, re.IGNORECASE)
    if gender_match:
        g = gender_match.group(1).upper()
        info["gender"] = "Male" if g.startswith("M") else ("Female" if g.startswith("F") else g)

    date_match = re.search(r"\b(?:Date|Admission Date)[\s:]+(\d{1,2}[-/\.][A-Za-z0-9]+[-/\.]\d{2,4})\b", text, re.IGNORECASE)
    if date_match:
        info["date"] = date_match.group(1)

    return info


def extract_diagnoses(text: str, sentences: List[str]) -> List[str]:
    """Extracts stated medical diagnoses and acute/chronic conditions."""
    diagnoses = []

    # Check for direct diagnosis header lines
    for line in text.split("\n"):
        line_clean = line.strip()
        m = re.search(r"(?:Primary\s*)?(?:Diagnosis|Impression|Assessment)[\s:]+(.+)$", line_clean, re.IGNORECASE)
        if m:
            diag_str = m.group(1).strip()
            # Clean trailing period
            diag_str = re.sub(r"\.+$", "", diag_str)
            if diag_str and diag_str not in diagnoses:
                diagnoses.append(diag_str)

    # Check for recognized medical conditions in sentences
    for sent in sentences:
        sent_lower = sent.lower()
        for cond in CONDITION_LEXICON:
            if re.search(r"\b" + re.escape(cond) + r"\b", sent_lower):
                # Don't duplicate if already in diagnoses
                if not any(cond in d.lower() for d in diagnoses):
                    # Capitalize nicely
                    diagnoses.append(cond.title())

    return list(dict.fromkeys(diagnoses))


def extract_symptoms(sentences: List[str]) -> List[str]:
    """Extracts clinical signs and symptoms using the medical symptom lexicon."""
    symptoms = set()
    for sent in sentences:
        sent_lower = sent.lower()
        # Don't extract symptoms from medication or test result lines
        if any(keyword in sent_lower for keyword in ["tablet", "mg/dl", "mmhg", "dissolve", "capsule"]):
            continue

        for symptom in SYMPTOM_LEXICON:
            if re.search(r"\b" + re.escape(symptom) + r"\b", sent_lower):
                symptoms.add(symptom.capitalize())

    return sorted(list(symptoms))


def extract_medicines(text: str) -> List[str]:
    """Extracts prescribed medicines along with strength, form, and frequency instructions."""
    medicines = []
    lines = text.split("\n")

    for line in lines:
        line_clean = line.strip()
        # Exclude lab values and vitals falsely matching dosage units
        if any(unit in line_clean.lower() for unit in ["mg/dl", "g/dl", "mmhg", "/mcl", "meq/l", "mg/l"]):
            continue
        if any(lab in line_clean.lower() for lab in ["sugar", "creatinine", "wbc", "crp", "electrolytes", "x-ray", "stool"]):
            continue

        # Check if line looks like a medicine prescription
        has_prefix = re.search(MED_PREFIXES, line_clean, re.IGNORECASE)
        has_dosage = re.search(DOSAGE_PATTERN, line_clean, re.IGNORECASE)

        if has_prefix or has_dosage:
            # Extract medicine name, dose, and frequency
            # Clean leading enumeration (e.g. 1. , 2) )
            cleaned = re.sub(r"^\d+[\.\)]\s*", "", line_clean)

            dose_m = re.search(DOSAGE_PATTERN, cleaned, re.IGNORECASE)
            dose_val = dose_m.group(1) if dose_m else ""

            freq_m = re.search(FREQ_PATTERN, cleaned, re.IGNORECASE)
            freq_val = freq_m.group(0) if freq_m else ""

            # Extract drug name
            # Strip prefix, dosage, and trailing instructions
            name_part = re.sub(MED_PREFIXES, "", cleaned, flags=re.IGNORECASE)
            if dose_val:
                name_part = name_part.split(dose_val)[0]
            name_part = re.sub(r"^[-–:]\s*", "", name_part).strip(" -:,")

            if name_part and len(name_part) >= 3:
                entry_str = f"{name_part}"
                if dose_val:
                    entry_str += f" ({dose_val})"
                if freq_val:
                    entry_str += f" - {freq_val}"
                medicines.append(entry_str)

    return list(dict.fromkeys(medicines))


def extract_tests_and_results(text: str) -> List[str]:
    """
    Extracts laboratory investigations, vital signs, and clinical tests
    preserving numbers and units (e.g., BP 130/80 mmHg, HbA1c 8.6%, FBS 184 mg/dL).
    """
    tests = []
    lines = text.split("\n")

    # Pattern for lab test: Test Name followed by colon or dash and value + unit
    lab_pattern = re.compile(
        r"([A-Za-z0-9\s\(\)/-]+?)[\s:]+([><]?\d+(?:[./]\d+)?\s*(?:mg/dl|g/dl|mmhg|/mcl|mg/l|%|°f|°c|meq/l|bpm)?(?:\s*\([A-Za-z\s]+\))?)",
        re.IGNORECASE
    )

    for line in lines:
        line_clean = line.strip(" -•*")
        if not line_clean:
            continue

        # Look for standard lab keywords
        lab_keywords = ["blood sugar", "fbs", "ppbs", "hba1c", "blood pressure", "bp", "wbc", "crp", "creatinine", "spo2", "temperature", "sodium", "potassium", "pulse", "x-ray", "hemoglobin", "platelet"]
        if any(k in line_clean.lower() for k in lab_keywords):
            # Exclude lines that are medications, follow-ups, advice, or demographics
            if any(w in line_clean.lower() for w in ["tablet", "capsule", "syrup", "patient", "discharge", "doctor", "review in opd", "follow up", "follow-up", "diet", "advice"]):
                continue
            m = lab_pattern.search(line_clean)
            if m:
                test_name = m.group(1).strip()
                test_val = m.group(2).strip()
                tests.append(f"{test_name}: {test_val}")
            else:
                tests.append(line_clean)

    return list(dict.fromkeys(tests))


def extract_recommendations(text: str) -> List[str]:
    """Extracts lifestyle, dietary recommendations, and precautions."""
    recs = []
    lines = text.split("\n")
    is_rec_section = False

    for line in lines:
        line_clean = line.strip(" -•*")
        if re.search(r"(?:Recommendations|Dietary|Advice|Instructions|Diet)", line_clean, re.IGNORECASE) and ":" in line_clean:
            is_rec_section = True
            # Check if advice is on the same line
            content = line_clean.split(":", 1)[1].strip()
            if content:
                recs.append(content)
            continue
        elif is_rec_section:
            if re.search(r"^[A-Z\s]{4,}:", line_clean):  # Next section header
                is_rec_section = False
            elif line_clean:
                recs.append(line_clean)

    return list(dict.fromkeys(recs))


def extract_follow_up(text: str) -> List[str]:
    """Extracts follow-up reviews and urgent instructions."""
    follow_ups = []
    lines = text.split("\n")
    is_fu_section = False

    for line in lines:
        line_clean = line.strip(" -•*")
        if re.search(r"(?:Follow-up|Review)", line_clean, re.IGNORECASE) and ":" in line_clean:
            is_fu_section = True
            content = line_clean.split(":", 1)[1].strip()
            if content:
                follow_ups.append(content)
            continue
        elif is_fu_section:
            if re.search(r"^[A-Z\s]{4,}:", line_clean):  # Next section
                is_fu_section = False
            elif line_clean:
                follow_ups.append(line_clean)

    return list(dict.fromkeys(follow_ups))


def extract_medical_information(raw_text: str) -> Dict[str, Any]:
    """
    Main entity extraction entry point.
    Returns structured medical data dictionary.
    """
    cleaned = clean_text(raw_text)
    sentences = segment_sentences(cleaned)

    return {
        "patient_info": extract_patient_info(cleaned),
        "diagnoses": extract_diagnoses(cleaned, sentences),
        "symptoms": extract_symptoms(sentences),
        "medicines": extract_medicines(cleaned),
        "tests": extract_tests_and_results(cleaned),
        "recommendations": extract_recommendations(cleaned),
        "follow_ups": extract_follow_up(cleaned)
    }
