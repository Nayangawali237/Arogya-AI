import io
import os
import shutil
from typing import Tuple
from pypdf import PdfReader
from PIL import Image

# Check for Tesseract availability in common paths on Windows
TESSERACT_CMD = shutil.which("tesseract")
if not TESSERACT_CMD:
    common_tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
    ]
    for path in common_tesseract_paths:
        if os.path.exists(path):
            TESSERACT_CMD = path
            break

try:
    import pytesseract
    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False


def extract_text_from_pdf(pdf_bytes: bytes) -> Tuple[str, bool]:
    """
    Extracts text from PDF bytes.
    Returns (extracted_text, is_scanned_ocr_used).
    """
    text = ""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
    except Exception as e:
        raise ValueError(f"Error reading PDF structure: {str(e)}")

    text = text.strip()
    # If direct text extraction extracted sufficient characters, return
    if len(text) > 30:
        return text, False

    # Scanned PDF fallback: try OCR if images can be extracted
    if TESSERACT_AVAILABLE and TESSERACT_CMD:
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            ocr_text = ""
            for page in reader.pages:
                for img in page.images:
                    image_obj = Image.open(io.BytesIO(img.data))
                    ocr_text += extract_text_from_image(image_obj) + "\n"
            if len(ocr_text.strip()) > 10:
                return ocr_text.strip(), True
        except Exception:
            pass

    if not text:
        raise ValueError("Could not extract readable text from PDF. The document may be empty or an image-only scan requiring local Tesseract OCR installation.")

    return text, False


def extract_text_from_image(image: Image.Image) -> str:
    """
    Extracts text from a PIL Image using Tesseract OCR with preprocessing.
    """
    if not TESSERACT_AVAILABLE or not TESSERACT_CMD:
        raise RuntimeError("Tesseract OCR is not installed or not found on system PATH. Please provide direct text or text-based PDF.")

    # Image enhancement: grayscale and thresholding
    gray_image = image.convert("L")
    # Quick binarization
    threshold = 140
    bw_image = gray_image.point(lambda p: 255 if p > threshold else 0)

    try:
        extracted = pytesseract.image_to_string(bw_image, config="--psm 6")
        if not extracted.strip():
            extracted = pytesseract.image_to_string(gray_image)
        return extracted.strip()
    except Exception as e:
        raise RuntimeError(f"OCR text extraction failed: {str(e)}")


def extract_text_from_upload(filename: str, file_bytes: bytes) -> Tuple[str, str]:
    """
    Unified extraction router.
    Returns (extracted_text, extraction_method).
    """
    if not file_bytes or len(file_bytes) == 0:
        raise ValueError("Uploaded file is empty.")

    ext = os.path.splitext(filename.lower())[1]

    if ext == ".txt":
        try:
            return file_bytes.decode("utf-8").strip(), "plain_text"
        except UnicodeDecodeError:
            return file_bytes.decode("latin-1").strip(), "plain_text_latin1"

    elif ext == ".pdf":
        text, used_ocr = extract_text_from_pdf(file_bytes)
        method = "pdf_ocr" if used_ocr else "pdf_native"
        return text, method

    elif ext in [".jpg", ".jpeg", ".png"]:
        try:
            img = Image.open(io.BytesIO(file_bytes))
            text = extract_text_from_image(img)
            if not text:
                raise ValueError("No text could be recognized in the image.")
            return text, "image_ocr"
        except Exception as e:
            raise ValueError(f"Image processing error: {str(e)}")

    else:
        raise ValueError(f"Unsupported file format '{ext}'. Allowed: .pdf, .txt, .jpg, .jpeg, .png")
