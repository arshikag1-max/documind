"""
OCR: scanned PDF aur images (png/jpg...) se text nikalna.

Tesseract (free, offline) use hota hai. Tesseract program machine par install hona chahiye:
  Windows: https://github.com/UB-Mannheim/tesseract/wiki  (installer chalao)
  Linux:   apt install tesseract-ocr
Non-default jagah install ho to .env mein TESSERACT_CMD=C:\\path\\to\\tesseract.exe set karo.
Hindi chahiye to installer mein "Hindi" language data select karo aur .env mein OCR_LANGS=eng+hin likho.
PDF pages ko image banane ke liye PyMuPDF use hota hai (pip install pymupdf, poppler ki zaroorat nahi).
"""
import io
import logging
import os
import shutil
import subprocess

logger = logging.getLogger("documind")

MAX_OCR_PAGES = 30      # bade scanned PDF par server atakne se bachane ke liye
RENDER_DPI = 200        # accuracy aur speed ke beech ka balance
MAX_IMAGE_SIDE = 4000   # bahut bade photo ko chhota karke OCR karo

WINDOWS_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]


class OcrError(Exception):
    """Message seedha user ko dikhaya ja sakta hai."""


def find_tesseract():
    configured = os.environ.get("TESSERACT_CMD", "").strip().strip('"').strip("'")
    if configured:
        # Galti se sirf folder ka path diya ho to usme tesseract.exe dhoondho
        if os.path.isdir(configured):
            configured = os.path.join(configured, "tesseract.exe")
        if os.path.isfile(configured):
            return configured
    found = shutil.which("tesseract")
    if found:
        return found
    for path in WINDOWS_PATHS:
        if os.path.exists(path):
            return path
    return None


_verified = set()


def _verify(command):
    """Tesseract ko ek baar --version se chalake dekho, taaki permission/broken install ka saaf message mile."""
    if command in _verified:
        return
    try:
        result = subprocess.run([command, "--version"], capture_output=True, timeout=30)
    except PermissionError:
        raise OcrError(
            "Windows blocked Tesseract from running (" + command + "). Reinstall Tesseract as administrator, "
            "or ask IT to allow it, or set TESSERACT_CMD in .env to a working tesseract.exe."
        )
    except OSError as error:
        raise OcrError("Could not run Tesseract at " + command + " (" + str(error) + ").")
    except subprocess.TimeoutExpired:
        raise OcrError("Tesseract did not respond. Please reinstall it.")
    if result.returncode != 0:
        raise OcrError("Tesseract at " + command + " is not working. Please reinstall it.")
    _verified.add(command)


def _languages():
    return os.environ.get("OCR_LANGS", "eng").strip() or "eng"


def _engine():
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        raise OcrError("OCR needs extra packages on the server (pip install pytesseract pillow pymupdf).")

    command = find_tesseract()
    if not command:
        raise OcrError(
            "OCR needs Tesseract installed on the server. Install it from "
            "https://github.com/UB-Mannheim/tesseract/wiki and restart the backend."
        )
    _verify(command)
    pytesseract.pytesseract.tesseract_cmd = command
    return pytesseract, Image


def _ocr_image(pytesseract, image):
    image = image.convert("RGB")
    longest = max(image.size)
    if longest > MAX_IMAGE_SIDE:
        scale = MAX_IMAGE_SIDE / longest
        image = image.resize((int(image.width * scale), int(image.height * scale)))
    try:
        return pytesseract.image_to_string(image, lang=_languages(), timeout=120)
    except pytesseract.TesseractError:
        logger.exception("Tesseract failed (languages: %s)", _languages())
        raise OcrError("OCR failed. Check that the language data for '" + _languages() + "' is installed.")
    except RuntimeError:
        raise OcrError("OCR timed out on this page.")
    except OSError as error:
        logger.exception("Could not start Tesseract")
        raise OcrError("Could not run Tesseract: " + str(error))


def ocr_image_bytes(content):
    pytesseract, Image = _engine()
    try:
        image = Image.open(io.BytesIO(content))
        image.load()
    except Exception:
        raise OcrError("Could not read this image. It may be corrupted.")
    return _ocr_image(pytesseract, image).strip()


def ocr_pdf_bytes(content):
    pytesseract, Image = _engine()
    try:
        import pymupdf
    except ImportError:
        raise OcrError("Scanned PDFs need PyMuPDF on the server (pip install pymupdf).")

    try:
        document = pymupdf.open(stream=content, filetype="pdf")
    except Exception:
        raise OcrError("Could not read this PDF. It may be corrupted or password-protected.")

    parts = []
    try:
        if document.needs_pass:
            raise OcrError("This PDF is password-protected.")
        for number, page in enumerate(document, start=1):
            if number > MAX_OCR_PAGES:
                logger.warning("OCR stopped after %d pages", MAX_OCR_PAGES)
                break
            pixmap = page.get_pixmap(dpi=RENDER_DPI)
            image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
            text = _ocr_image(pytesseract, image).strip()
            if text:
                parts.append("Page " + str(number) + ":\n" + text)
    finally:
        document.close()

    return "\n\n".join(parts)