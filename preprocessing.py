import re
from typing import List
import nltk
from nltk.tokenize import sent_tokenize
from nltk.corpus import stopwords

# Ensure NLTK data is ready
try:
    _STOPWORDS = set(stopwords.words("english"))
except LookupError:
    nltk.download("stopwords", quiet=True)
    _STOPWORDS = set(stopwords.words("english"))

# Critical clinical qualifiers and frequency terms that should NEVER be removed
PRESERVED_WORDS = {
    "no", "not", "none", "neither", "without", "mild", "moderate", "severe",
    "acute", "chronic", "normal", "elevated", "high", "low", "positive", "negative",
    "oral", "daily", "twice", "thrice", "once", "before", "after", "meals", "bedtime"
}

# Medical abbreviations to protect from being treated as sentence boundaries
MEDICAL_ABBREVIATIONS = [
    r"Dr\.", r"Mr\.", r"Mrs\.", r"Ms\.", r"Tab\.", r"Cap\.", r"Inj\.", r"Syp\.",
    r"mg\.", r"ml\.", r"mcg\.", r"gm\.", r"vs\.", r"approx\.", r"dept\.", r"no\."
]


def clean_text(raw_text: str) -> str:
    """
    Cleans raw medical text:
    - Normalizes carriage returns and multiple newlines
    - Strips unwanted non-printable characters
    - Normalizes whitespace while preserving formatting needed for tabular data
    """
    if not raw_text:
        return ""

    # Replace windows line endings
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    # Replace weird unicode dashes and quotes with standard ASCII
    text = re.sub(r"[\u2010\u2011\u2012\u2013\u2014\u2015]", "-", text)
    text = re.sub(r"[\u2018\u2019]", "'", text)
    text = re.sub(r"[\u201C\u201D]", '"', text)

    # Normalize multiple horizontal spaces into a single space
    text = re.sub(r"[ \t]+", " ", text)

    # Collapse more than two consecutive newlines into two
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def segment_sentences(text: str) -> List[str]:
    """
    Segments medical text into clean sentences without falsely splitting on
    common clinical abbreviations (Dr., Tab., mg., etc.).
    """
    cleaned = clean_text(text)
    if not cleaned:
        return []

    # Protect abbreviations by temporarily replacing period with placeholder
    protected = cleaned
    for abbr in MEDICAL_ABBREVIATIONS:
        pattern = re.compile(abbr, re.IGNORECASE)
        protected = pattern.sub(lambda m: m.group(0).replace(".", "__DOT__"), protected)

    # Split lines that represent clear list items (e.g. 1. , -, •)
    lines = protected.split("\n")
    raw_sentences = []
    for line in lines:
        line_str = line.strip()
        if not line_str:
            continue

        # If it's a bulleted list item or heading, keep as a distinct sentence
        if re.match(r"^(\d+[\.\)]|[-•*])\s+", line_str) or line_str.endswith(":"):
            raw_sentences.append(line_str)
        else:
            try:
                sents = sent_tokenize(line_str)
                raw_sentences.extend(sents)
            except Exception:
                # Fallback simple regex split
                sents = re.split(r"(?<=[.!?])\s+", line_str)
                raw_sentences.extend(sents)

    # Restore placeholders
    final_sentences = []
    for s in raw_sentences:
        restored = s.replace("__DOT__", ".").strip()
        # Clean up any leftover list bullet prefixes for clean presentation
        cleaned_sent = re.sub(r"^[-•*]\s*", "", restored)
        if len(cleaned_sent) > 2:
            final_sentences.append(cleaned_sent)

    return final_sentences


def tokenize_preserve_medical(sentence: str) -> List[str]:
    """
    Tokenizes a sentence while strictly keeping intact:
    - Dosages and quantities (e.g., '500 mg', '625mg')
    - Ratio/blood pressure values (e.g., '140/90')
    - Decimal numbers (e.g., '9.5', '1.0')
    - Lab units (e.g., 'mg/dL', 'mmHg', '/mcL', '°F')
    """
    # Regex captures:
    # 1. Complex numbers with slashes, decimals, percentages, or units (e.g. 140/90, 9.5, 8.6%)
    # 2. Hyphenated medical terms (e.g. Amoxicillin-Clavulanate)
    # 3. Standard words and alphanumeric tokens
    pattern = r"\b\d+(?:[./]\d+)?(?:\s?(?:mg|g|mcg|ml|mmhg|g/dl|mg/dl|/mcl|bpm|%|°f|°c))?\b|\b\w+(?:-\w+)*\b"
    tokens = re.findall(pattern, sentence, re.IGNORECASE)
    return tokens


def preprocess_for_nlp(sentence: str) -> List[str]:
    """
    Prepares a sentence for TextRank / feature extraction:
    - Lowercases words
    - Filters general stopwords
    - Explicitly preserves medical clinical entities, numbers, and dosages
    """
    tokens = tokenize_preserve_medical(sentence)
    filtered = []
    for token in tokens:
        lower_token = token.lower().strip()
        # If token contains digits, always preserve
        if any(char.isdigit() for char in lower_token):
            filtered.append(lower_token)
        elif lower_token in PRESERVED_WORDS:
            filtered.append(lower_token)
        elif lower_token not in _STOPWORDS and len(lower_token) > 1:
            filtered.append(lower_token)

    return filtered
