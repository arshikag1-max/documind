"""
Uploaded file se plain text nikalne ka kaam.

app/rag.py ko chhuye bina naye file types support karne ke liye alag module.
Har extractor bytes leta hai aur text return karta hai. Koi bhi problem ho to
FileExtractError raise hota hai, jiska message seedha user ko dikhaya ja sakta hai.
"""
import csv
import io
import logging
import os

from app.ocr import OcrError

logger = logging.getLogger("documind")

MAX_UPLOAD_BYTES = 10 * 1024 * 1024   # 10 MB
MAX_TEXT_CHARS = 2_000_000            # itne bade text ke embeddings DB mein JSON ban kar bhaari ho jaate hain
MAX_SCANNED_ROWS = 200_000            # spreadsheet mein khali rows par ruk jaane ke liye

IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"]

SUPPORTED_EXTENSIONS = [".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".md", ".csv", ".json"] + IMAGE_EXTENSIONS

# Ye formats text hi hain, isliye viewer unhe original form mein dikha sakta hai
PLAIN_EXTENSIONS = [".txt", ".md", ".csv", ".json"]

# Purane binary formats ko parse karne ke liye alag tools (LibreOffice etc.) chahiye
LEGACY_FORMATS = {".doc": ".docx", ".xls": ".xlsx", ".ppt": ".pptx"}


class FileExtractError(Exception):
    pass


def decode_text(content):
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Windows (Notepad/Excel) ki purani files aksar cp1252 hoti hain
        return content.decode("cp1252", errors="replace")


def _cell_to_str(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _rows_to_text(sheet_name, rows):
    """
    Table ki har row ko "Header: value; Header: value" line banata hai.
    Chunking word-based hai, isliye har line mein header hona zaroori hai,
    warna chunk ke andar numbers ka matlab pata nahi chalta.
    """
    rows = [row for row in rows if any(cell != "" for cell in row)]
    if not rows:
        return ""

    header = rows[0]
    lines = []
    if sheet_name:
        lines.append("Sheet: " + sheet_name)

    if len(rows) == 1:
        lines.append("; ".join(cell for cell in header if cell != ""))
        return "\n".join(lines)

    labels = []
    for index, cell in enumerate(header):
        labels.append(cell if cell != "" else "Column " + str(index + 1))

    for row in rows[1:]:
        pairs = []
        for index, cell in enumerate(row):
            if cell == "":
                continue
            label = labels[index] if index < len(labels) else "Column " + str(index + 1)
            pairs.append(label + ": " + cell)
        if pairs:
            lines.append("; ".join(pairs))

    return "\n".join(lines)


def _extract_plain(content):
    return decode_text(content)


def _extract_csv(content):
    text = decode_text(content)
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel

    rows = []
    for row in csv.reader(io.StringIO(text), dialect):
        rows.append([cell.strip() for cell in row])
        if len(rows) > MAX_SCANNED_ROWS:
            raise FileExtractError("This CSV has too many rows.")
    return _rows_to_text(None, rows)


def _extract_pdf(content):
    # Lazy import: sirf PDF upload par rag.py load hota hai
    from app.rag import extract_text_from_pdf
    text = extract_text_from_pdf(content)
    if text and text.strip():
        return text
    # Text layer nahi hai: scanned PDF hai, OCR se padho
    from app.ocr import ocr_pdf_bytes
    return ocr_pdf_bytes(content)


def _extract_image(content):
    from app.ocr import ocr_image_bytes
    return ocr_image_bytes(content)


def _extract_docx(content):
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(io.BytesIO(content))
    parts = []

    # Body ke elements ko order mein padho, taaki paragraphs aur tables sahi jagah aayein
    for child in doc.element.body.iterchildren():
        if child.tag.endswith("}p"):
            text = Paragraph(child, doc).text.strip()
            if text:
                parts.append(text)
        elif child.tag.endswith("}tbl"):
            table = Table(child, doc)
            for row in table.rows:
                cells = []
                for cell in row.cells:
                    cell_text = cell.text.strip().replace("\n", " ")
                    # Merged cells ek hi text baar-baar dete hain
                    if cell_text and (not cells or cell_text != cells[-1]):
                        cells.append(cell_text)
                if cells:
                    parts.append(" | ".join(cells))

    return "\n".join(parts)


def _extract_xlsx(content):
    from openpyxl import load_workbook

    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    sheets = []
    try:
        for sheet in workbook.worksheets:
            rows = []
            for scanned, row in enumerate(sheet.iter_rows(values_only=True)):
                if scanned >= MAX_SCANNED_ROWS:
                    break
                rows.append([_cell_to_str(cell) for cell in row])
            sheet_text = _rows_to_text(sheet.title, rows)
            if sheet_text:
                sheets.append(sheet_text)
    finally:
        workbook.close()

    return "\n\n".join(sheets)


def _collect_pptx_shapes(shapes, lines):
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            _collect_pptx_shapes(shape.shapes, lines)
            continue

        if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
            text = shape.text_frame.text.strip()
            if text:
                lines.append(text)

        if getattr(shape, "has_table", False) and shape.has_table:
            for row in shape.table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                cells = [cell for cell in cells if cell]
                if cells:
                    lines.append(" | ".join(cells))


def _extract_pptx(content):
    from pptx import Presentation

    presentation = Presentation(io.BytesIO(content))
    slides = []

    for number, slide in enumerate(presentation.slides, start=1):
        lines = []
        _collect_pptx_shapes(slide.shapes, lines)

        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                lines.append("Notes: " + notes)

        if lines:
            slides.append("Slide " + str(number) + ":\n" + "\n".join(lines))

    return "\n\n".join(slides)


EXTRACTORS = {
    ".pdf": _extract_pdf,
    ".docx": _extract_docx,
    ".xlsx": _extract_xlsx,
    ".pptx": _extract_pptx,
    ".txt": _extract_plain,
    ".md": _extract_plain,
    ".json": _extract_plain,
    ".csv": _extract_csv,
}
for _ext in IMAGE_EXTENSIONS:
    EXTRACTORS[_ext] = _extract_image

# python package jo kisi format ke liye install honi chahiye (error message ke liye)
REQUIRED_PACKAGES = {
    ".docx": "python-docx",
    ".xlsx": "openpyxl",
    ".pptx": "python-pptx",
}


def extract_text(filename, content):
    extension = os.path.splitext((filename or "").lower())[1]

    if extension in LEGACY_FORMATS:
        raise FileExtractError(
            "Old " + extension + " files are not supported. "
            "Please save it as " + LEGACY_FORMATS[extension] + " and upload again."
        )

    if extension not in EXTRACTORS:
        supported = ", ".join(SUPPORTED_EXTENSIONS)
        raise FileExtractError("Unsupported file type. Supported types: " + supported + ".")

    if len(content) == 0:
        raise FileExtractError("The file is empty.")

    if len(content) > MAX_UPLOAD_BYTES:
        raise FileExtractError("File is too large. Maximum size is " + str(MAX_UPLOAD_BYTES // (1024 * 1024)) + " MB.")

    try:
        text = EXTRACTORS[extension](content)
    except FileExtractError:
        raise
    except OcrError as error:
        raise FileExtractError(str(error))
    except ImportError:
        package = REQUIRED_PACKAGES.get(extension, "the required package")
        logger.exception("Missing dependency for %s", extension)
        raise FileExtractError("Server is missing a dependency for " + extension + " files (pip install " + package + ").")
    except Exception:
        logger.exception("Could not extract text from %s", filename)
        raise FileExtractError("Could not read this file. It may be corrupted or password-protected.")

    text = text.strip()

    if not text:
        message = "No readable text found in this file."
        if extension == ".pdf":
            message += " The OCR could not find any text in it."
        raise FileExtractError(message)

    if len(text) > MAX_TEXT_CHARS:
        raise FileExtractError("This file has too much text to process. Please upload a smaller file.")

    return text