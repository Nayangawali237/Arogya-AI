# ArogyaAI: Medical Report Analyzer
### An English-to-Marathi Medical Report Summarizer & Entity Validator Using NLP

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

ArogyaAI is a B.Tech NLP mini-project designed to process raw medical reports (PDFs, images, or clinical text), extract structured clinical entities, perform graph-based extractive summarization (TextRank), translate the clinical findings into Marathi, validate against medical information loss, and export a clean bilingual PDF report.

---

## 🌟 Architecture & NLP Pipeline

```text
English Medical Report (PDF / Image / Text)
                   ↓
Text Extraction & OCR (pypdf / pytesseract)
                   ↓
NLP Preprocessing (Tokenization, Sentence Segmentation, Medical Unit Preservation)
                   ↓
Clinical Information Extraction (Rule-based NER: Diagnoses, Symptoms, Dosages, Labs)
                   ↓
Extractive Summarization (Graph-based TextRank with Clinical Salience Boost)
                   ↓
English Medical Summary
                   ↓
English → Marathi Machine Translation (Glossary + Linguistic Mapping)
                   ↓
Clinical Entity Validation (Cross-Verification for Dosages, Numbers & Medicines)
                   ↓
Download Bilingual Clinical Summary PDF
```

---

## 🚀 Key Features

1. **Multi-Format Input & Ingestion**:
   - Native PDF extraction via `pypdf`.
   - Optical Character Recognition (OCR) for scanned documents via `pytesseract`.
   - Direct prescription and clinical text input with 3 pre-loaded fictional medical cases.

2. **Specialized Clinical Preprocessing**:
   - Preserves numerical values, ratios, and critical lab units (`Hb: 9.5 g/dL`, `BP: 130/80 mmHg`, `500 mg`).
   - Protects medical abbreviations (`Dr.`, `Tab.`, `Cap.`, `mg.`) from erroneous sentence splits.

3. **Structured Medical Information Extraction**:
   - Extracts Patient Demographics, Diagnoses, Symptoms, Medicines with dosages/frequencies, Laboratory investigations, Dietary advice, and Follow-up instructions.

4. **Graph-based TextRank Extractive Summarizer**:
   - Computes lexical similarity graph across clinical sentences.
   - Clinical salience weighting guarantees retention of primary diagnosis and prescription sentences without hallucinating medical facts.

5. **English-to-Marathi Medical Translation**:
   - Domain-specific medical glossary (`data/glossary.json`) ensuring Devanagari terminology while keeping dosages and international drug names intact.

6. **Automated Clinical Entity Validator**:
   - Detects omitted medicines or missing numeric dosages across original text, summary, and translation.

7. **Downloadable Bilingual PDF**:
   - Formatted clinical summary report generated with ReportLab.

8. **Zero Data Retention Privacy**:
   - Reports are processed in-memory and buffers are wiped immediately after inference.

---

## 📊 Quantitative NLP Evaluation

Calculated using `evaluation/evaluate.py` against reference clinical benchmarks:

| Metric | Score | Percentage |
| :--- | :--- | :--- |
| **ROUGE-1 F1** | `0.7629` | **76.29%** |
| **ROUGE-2 F1** | `0.6640` | **66.40%** |
| **ROUGE-L F1** | `0.7479` | **74.79%** |
| **BLEU Score** | `0.0418` | **4.18%** |

---

## 🛠️ Quick Start Guide

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/your-username/ArogyaAI.git
cd ArogyaAI
pip install -r requirements.txt
```

### 2. Run the Application
```bash
uvicorn app.main:app --reload
```
Open your browser at `http://127.0.0.1:8000`.

### 3. Run Automated Tests
```bash
python tests/test_pipeline.py
```

### 4. Run Benchmark Evaluation
```bash
python evaluation/evaluate.py
```

---

## 📁 Project Structure

```text
ArogyaAI/
├── app/
│   ├── main.py              # FastAPI application & API endpoints
│   ├── preprocessing.py     # Sentence segmentation & medical tokenizer
│   ├── ocr.py               # PDF and Tesseract image extraction
│   ├── extraction.py        # Clinical NER & structured entity extraction
│   ├── summarizer.py        # TextRank extractive summarizer
│   ├── translator.py        # English to Marathi clinical translation
│   ├── validator.py         # Clinical preservation verification
│   ├── pdf_generator.py     # ReportLab PDF report builder
│   └── templates/
│       └── index.html       # Web interface template
├── static/
│   ├── style.css            # Responsive clinical UI stylesheet
│   └── script.js            # Frontend interactivity & API connector
├── data/
│   ├── glossary.json        # English-to-Marathi medical dictionary
│   └── sample_reports/      # Fictional clinical test cases (PDF & TXT)
├── evaluation/
│   ├── dataset.json         # Evaluation reference benchmark
│   └── evaluate.py          # ROUGE & BLEU evaluation script
├── tests/
│   └── test_pipeline.py     # 9-point unit and integration test suite
├── requirements.txt         # Project dependencies
├── README.md                # Documentation
└── .gitignore
```

---

## ⚠️ Academic Disclaimer

This project is an academic prototype built for learning and demonstration. The summaries and translations are for educational and informational purposes only and must not be used for actual diagnostic or therapeutic decisions without consultation with a licensed medical professional.
