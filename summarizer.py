import math
import re
from typing import List, Dict, Any
import numpy as np
import networkx as nx
from app.preprocessing import segment_sentences, preprocess_for_nlp, clean_text


def _sentence_similarity(tokens1: List[str], tokens2: List[str]) -> float:
    """
    Computes lexical similarity between two sentences based on token overlap
    normalized by logarithmic lengths (classic Mihalcea & Tarau TextRank formula).
    """
    if not tokens1 or not tokens2:
        return 0.0

    set1 = set(tokens1)
    set2 = set(tokens2)
    common_tokens = set1.intersection(set2)

    if not common_tokens:
        return 0.0

    norm = math.log10(len(tokens1) + 1) + math.log10(len(tokens2) + 1)
    if norm <= 0:
        return 0.0

    return len(common_tokens) / norm


def _build_similarity_matrix(sentences: List[str], tokenized_sentences: List[List[str]]) -> np.ndarray:
    """
    Constructs weighted adjacency matrix for the TextRank sentence graph.
    Applies clinical keyword salience boost for sentences containing dosages,
    diagnoses, or laboratory values.
    """
    n = len(sentences)
    sim_matrix = np.zeros((n, n), dtype=float)

    # Clinical salience keywords
    salience_keywords = {
        "diagnosis", "diagnosed", "impression", "prescribed", "tablet", "cap",
        "mg", "bp", "sugar", "hba1c", "fever", "pain", "daily", "advice",
        "recommendation", "emergency", "follow", "review"
    }

    for i in range(n):
        for j in range(n):
            if i != j:
                base_sim = _sentence_similarity(tokenized_sentences[i], tokenized_sentences[j])
                # Clinical salience multiplier
                t1_lower = {t.lower() for t in tokenized_sentences[i]}
                t2_lower = {t.lower() for t in tokenized_sentences[j]}
                boost = 1.0
                if any(k in t1_lower for k in salience_keywords):
                    boost += 0.25
                if any(k in t2_lower for k in salience_keywords):
                    boost += 0.25
                sim_matrix[i][j] = base_sim * boost

    return sim_matrix


def textrank_summarize(raw_text: str, max_sentences: int = 5) -> str:
    """
    Primary Extractive Summarizer using Graph-based TextRank algorithm.
    - Preserves clinical terminology, dosages, and test values.
    - Generates 4 to 6 coherent, factual sentences.
    - Guarantees no hallucinated facts.
    """
    cleaned = clean_text(raw_text)
    raw_sentences = segment_sentences(cleaned)

    # Filter out pure headers (e.g. 'CHIEF COMPLAINTS & DIAGNOSIS:', 'PATIENT DISCHARGE SUMMARY')
    sentences = []
    for s in raw_sentences:
        s_clean = s.strip()
        # If it's just uppercase title or ends with colon with fewer than 4 words
        if s_clean.isupper() or (s_clean.endswith(":") and len(s_clean.split()) <= 4):
            continue
        sentences.append(s_clean)

    if not sentences:
        sentences = raw_sentences

    if not sentences:
        return ""

    # If the text is short (<= max_sentences), return the cleaned text
    if len(sentences) <= max_sentences:
        return "\n".join(sentences)

    # Tokenize each sentence with medical stopword preservation
    tokenized = [preprocess_for_nlp(s) for s in sentences]

    # Build similarity graph
    sim_matrix = _build_similarity_matrix(sentences, tokenized)

    # Graph representation
    nx_graph = nx.from_numpy_array(sim_matrix)

    try:
        scores = nx.pagerank(nx_graph, alpha=0.85, max_iter=200, weight='weight')
    except Exception:
        # Fallback to degree centrality if pagerank fails to converge
        scores = nx.degree_centrality(nx_graph)

    # Rank sentence indices by score
    ranked_indices = sorted(((scores[i], i) for i in range(len(sentences))), reverse=True)

    # Determine sentence target count
    target_count = min(max_sentences, len(sentences))
    target_count = max(3, target_count)

    # Select top scored sentences
    selected_indices = [idx for _, idx in ranked_indices[:target_count]]

    # Ensure key clinical components are represented:
    # 1. Diagnosis sentence
    diag_indices = [i for i, s in enumerate(sentences) if any(w in s.lower() for w in ["diagnosis", "diagnosed", "impression", "assessment"])]
    if diag_indices and not any(i in selected_indices for i in diag_indices):
        selected_indices[-1] = diag_indices[0]

    # 2. Medication / Treatment sentence
    med_indices = [i for i, s in enumerate(sentences) if any(w in s.lower() for w in ["tablet", "mg", "prescribed", "rx", "daily", "twice"])]
    if med_indices and not any(i in selected_indices for i in med_indices):
        selected_indices[-2] = med_indices[0]

    # Sort selected sentences in original chronological order for coherence
    selected_indices = sorted(list(set(selected_indices)))

    summary_sentences = []
    for i in selected_indices:
        s = sentences[i].strip()
        # Clean leading list markers like "1. ", "2. ", "• "
        s_clean = re.sub(r"^(\d+[\.\)]\s*|[•\-\*]\s*)", "", s).strip()
        if not s_clean:
            s_clean = s
        if not s_clean.endswith((".", "!", "?")):
            s_clean += "."
        summary_sentences.append(s_clean)

    return " ".join(summary_sentences)
