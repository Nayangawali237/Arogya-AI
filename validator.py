import re
from typing import Dict, List, Any


def extract_numerical_entities(text: str) -> List[str]:
    """
    Extracts numerical figures, lab values, and dosages from text:
    e.g. 500 mg, 140/90, 8.6 %, 184 mg/dL, 1.0 mg/dL.
    """
    if not text:
        return []

    # Match dosage with unit or standalone clinical numbers/ratios
    pattern = r"\b\d+(?:[./]\d+)?\s*(?:mg/dl|g/dl|mmhg|/mcl|mg/l|%|°f|°c|meq/l|bpm|mg|g|mcg|ml|iu|puffs?|sachets?)?\b"
    matches = re.findall(pattern, text, re.IGNORECASE)

    # Normalize whitespace inside matches
    normalized = []
    for m in matches:
        m_clean = re.sub(r"\s+", " ", m.strip()).lower()
        # Filter out trivial 1-digit numbers like enumeration '1', '2'
        if m_clean.isdigit() and len(m_clean) < 2:
            continue
        if m_clean:
            normalized.append(m_clean)

    return list(dict.fromkeys(normalized))


def extract_core_medicine_names(medicines: List[str]) -> List[str]:
    """Extracts raw drug names from structured medicine entries."""
    core_names = []
    for med in medicines:
        # Strip dosage, parenthesis, frequency
        clean_name = re.sub(r"\(.*?\)", "", med)
        clean_name = re.sub(r"-.*$", "", clean_name).strip()
        # Take the principal word (e.g., Metformin, Ciprofloxacin)
        words = [w for w in re.findall(r"\b[A-Za-z]{4,}\b", clean_name) if w.lower() not in ["tablet", "capsule", "syrup", "daily", "twice"]]
        for w in words:
            core_names.append(w.lower())
    return list(dict.fromkeys(core_names))


def validate_clinical_preservation(
    original_text: str,
    english_summary: str,
    marathi_translation: str,
    extracted_entities: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Compares:
    Original Report -> English Summary -> Marathi Translation

    Validates that critical clinical information (dosages, numbers, drug names,
    key diagnoses) is preserved accurately and not dropped during summarization or translation.
    """
    warnings = []

    orig_numbers = extract_numerical_entities(original_text)
    summary_numbers = extract_numerical_entities(english_summary)
    marathi_numbers = extract_numerical_entities(marathi_translation)

    # 1. Validation: English Summary -> Marathi Translation (Critical)
    # Any number present in English summary must appear in Marathi output
    for num in summary_numbers:
        # Extract the numeric component (e.g., '500' from '500 mg' or '140/90' from '140/90 mmhg')
        digits_match = re.search(r"\d+(?:[./]\d+)?", num)
        if digits_match:
            digit_val = digits_match.group(0)
            if not any(digit_val in m_num for m_num in marathi_numbers) and digit_val not in marathi_translation:
                warnings.append(
                    f"Numerical value or dosage '{num}' was present in the English summary but could not be detected in the Marathi translated output."
                )

    # 2. Validation: Original Report -> English Summary (Informational)
    # Check if key extracted medicines were retained in the English summary
    medicines = extracted_entities.get("medicines", [])
    core_drugs = extract_core_medicine_names(medicines)
    missing_drugs = []
    for drug in core_drugs:
        if drug not in english_summary.lower():
            missing_drugs.append(drug.capitalize())

    if missing_drugs:
        warnings.append(
            f"Prescribed medication(s) {', '.join(missing_drugs)} mentioned in original report were omitted in the extractive English summary."
        )

    # 3. Check Diagnoses preservation
    diagnoses = extracted_entities.get("diagnoses", [])
    for diag in diagnoses:
        # Check first key word of diagnosis (e.g. Diabetes, Pneumonia, Gastroenteritis)
        diag_words = [w.lower() for w in re.findall(r"\b[A-Za-z]{4,}\b", diag)]
        if diag_words:
            key_term = diag_words[0]
            if key_term not in english_summary.lower() and key_term not in marathi_translation.lower():
                warnings.append(
                    f"Primary condition keyword '{diag}' could not be identified in the English summary or Marathi translation."
                )

    status = "passed" if len(warnings) == 0 else "warning"

    return {
        "status": status,
        "warnings": warnings,
        "checked_metrics": {
            "original_entities_count": len(orig_numbers),
            "summary_entities_count": len(summary_numbers),
            "marathi_entities_count": len(marathi_numbers)
        }
    }
