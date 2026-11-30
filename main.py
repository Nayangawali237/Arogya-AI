import os
from typing import Optional
from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException, Response
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.ocr import extract_text_from_upload
from app.preprocessing import clean_text
from app.extraction import extract_medical_information
from app.summarizer import textrank_summarize
from app.translator import translate_english_to_marathi, generate_marathi_clinical_summary
from app.validator import validate_clinical_preservation
from app.pdf_generator import generate_summary_pdf

app = FastAPI(
    title="ArogyaAI - Medical Report Analyzer",
    description="English-to-Marathi Medical Report Summarizer & Entity Validator using NLP",
    version="1.0.0"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(os.path.dirname(BASE_DIR), "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR, exist_ok=True)
if not os.path.exists(TEMPLATES_DIR):
    os.makedirs(TEMPLATES_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serves the main application web interface."""
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/api/health")
async def health_check():
    """Liveness health check endpoint."""
    return {
        "status": "healthy",
        "service": "ArogyaAI Medical Report Analyzer",
        "version": "1.0.0"
    }


@app.post("/api/analyze")
async def analyze_medical_report(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None)
):
    """
    Main NLP pipeline router:
    1. Ingestion: Reads file into memory or accepts raw text (Privacy-first: no permanent storage).
    2. Extraction: Direct PDF parsing or Tesseract OCR.
    3. NLP Preprocessing: Cleans and tokenizes text.
    4. Information Extraction: Identifies diagnoses, symptoms, medicines, lab tests.
    5. TextRank Summarization: Generates concise clinical summary.
    6. Machine Translation: Translates English summary to Marathi.
    7. Validation: Checks preservation of critical clinical entities and dosages.
    """
    raw_content = ""
    extraction_method = "direct_text"

    try:
        if file is not None and file.filename:
            file_bytes = await file.read()
            if not file_bytes:
                raise HTTPException(status_code=400, detail="Uploaded file is empty.")
            raw_content, extraction_method = extract_text_from_upload(file.filename, file_bytes)
            # Memory safety: delete raw bytes reference
            del file_bytes
        elif text and text.strip():
            raw_content = text.strip()
            extraction_method = "user_input_text"
        else:
            raise HTTPException(
                status_code=400,
                detail="Please upload a valid file (PDF/Image) or provide medical text."
            )

        cleaned_text = clean_text(raw_content)
        if len(cleaned_text) < 15:
            raise HTTPException(
                status_code=400,
                detail="Extracted content is too short to be a valid medical report. Please check input."
            )

        # 1. Medical Entity & Information Extraction
        entities = extract_medical_information(cleaned_text)

        # 2. TextRank Extractive Summarization
        english_summary = textrank_summarize(cleaned_text, max_sentences=5)

        # 3. English to Marathi Medical Translation & Clinical Summary
        marathi_summary = translate_english_to_marathi(english_summary)
        marathi_structured = generate_marathi_clinical_summary(entities, english_summary)

        # 4. Clinical Validation
        validation = validate_clinical_preservation(
            original_text=cleaned_text,
            english_summary=english_summary,
            marathi_translation=marathi_summary,
            extracted_entities=entities
        )

        return JSONResponse(content={
            "status": "success",
            "extraction_method": extraction_method,
            "raw_text": cleaned_text,
            "entities": entities,
            "english_summary": english_summary,
            "marathi_summary": marathi_summary,
            "marathi_structured_summary": marathi_structured,
            "validation": validation
        })

    except HTTPException:
        raise
    except ValueError as ve:
        return JSONResponse(status_code=400, content={"detail": str(ve)})
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"detail": f"An unexpected processing error occurred: {str(e)}"}
        )


@app.post("/api/download-pdf")
async def download_summary_pdf(payload: dict):
    """
    Generates and serves a downloadable clinical summary PDF.
    """
    try:
        pdf_bytes = generate_summary_pdf(payload)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=ArogyaAI_Report_Summary.pdf"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
