"""
Word / Excel / PowerPoint files ka "jaisa upload kiya waisa hi" preview.

Browser in formats ko render nahi kar sakta, isliye LibreOffice (headless) se file ko PDF mein convert
karte hain aur viewer wo PDF dikhata hai. Fonts, tables, images aur layout original jaise rehte hain.

- Upload ke baad conversion background mein ho jaata hai, taaki View dabate hi preview ready mile.
- Jo preview ready na ho, wo View par pehli baar banta hai. Convert hua PDF cache hota hai.
- LibreOffice na mile ya conversion fail ho to PreviewUnavailable raise hota hai;
  frontend tab extracted text dikhata hai.

LibreOffice kaise milta hai: .env ka SOFFICE_PATH, phir PATH (soffice/libreoffice),
phir Windows/Mac ke default install paths.
"""
import logging
import os
import shutil
import signal
import subprocess
import tempfile
import threading
from pathlib import Path

from app.database import get_document_file, get_document_preview, set_document_preview
from app.file_store import stored_path, remove_stored

logger = logging.getLogger("documind")

OFFICE_EXTENSIONS = [".docx", ".xlsx", ".pptx"]
CONVERT_TIMEOUT_SECONDS = 90

_DEFAULT_PATHS = [
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
]

# LibreOffice heavy hai: ek waqt par ek hi conversion chalata hai
_convert_lock = threading.Lock()


class PreviewUnavailable(Exception):
    pass


def needs_preview(filename):
    return os.path.splitext((filename or "").lower())[1] in OFFICE_EXTENSIONS


def find_soffice():
    candidates = [os.getenv("SOFFICE_PATH"), shutil.which("soffice"), shutil.which("libreoffice")] + _DEFAULT_PATHS
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def _kill_process_tree(process):
    # soffice launcher ek child (soffice.bin) chalata hai; dono band hone chahiye
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except Exception:
        process.kill()


def _convert_to_pdf(soffice, source_path, out_dir):
    # Har conversion ko apna temporary profile milta hai, isliye alag processes aapas mein nahi takraate
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile_dir:
        command = [
            soffice, "--headless", "--norestore", "--nolockcheck", "--nodefault", "--nologo",
            "-env:UserInstallation=" + Path(profile_dir).resolve().as_uri(),
            "--convert-to", "pdf", "--outdir", out_dir, source_path,
        ]
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=(os.name != "nt"),
        )
        try:
            process.communicate(timeout=CONVERT_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            _kill_process_tree(process)
            process.communicate()
            raise PreviewUnavailable("Preview took too long to generate.")
        except OSError:
            raise PreviewUnavailable("Could not start LibreOffice.")

    pdf_path = os.path.splitext(source_path)[0] + ".pdf"
    if not os.path.exists(pdf_path):
        raise PreviewUnavailable("Could not generate the preview for this file.")
    return pdf_path


def _cached_preview(user_id, filename):
    name = get_document_preview(user_id, filename)
    if not name:
        return None
    path = stored_path(user_id, name)
    return path if os.path.exists(path) else None


def ensure_preview(user_id, filename):
    """
    Preview PDF ka path return karta hai (jarurat ho to banata hai).
    None: original file store nahi hai (ya conversion ke beech badal/delete ho gayi).
    PreviewUnavailable: LibreOffice nahi hai ya conversion fail hua.
    """
    cached = _cached_preview(user_id, filename)
    if cached:
        return cached

    with _convert_lock:
        # Lock ka wait karte waqt doosre request ne bana diya ho sakta hai
        cached = _cached_preview(user_id, filename)
        if cached:
            return cached

        original = get_document_file(user_id, filename)
        if not original:
            return None
        source_path = stored_path(user_id, original["stored_name"])
        if not os.path.exists(source_path):
            return None

        soffice = find_soffice()
        if not soffice:
            raise PreviewUnavailable("Preview needs LibreOffice installed on the server.")

        pdf_path = _convert_to_pdf(soffice, source_path, os.path.dirname(source_path))
        pdf_name = os.path.basename(pdf_path)

        # Conversion ke dauran same filename dobara upload / delete hua to ye preview purana hai
        current = get_document_file(user_id, filename)
        if not current or current["stored_name"] != original["stored_name"]:
            remove_stored(user_id, pdf_name)
            return None

        previous = set_document_preview(user_id, filename, pdf_name)
        if previous and previous != pdf_name:
            remove_stored(user_id, previous)
        return pdf_path


def prepare_preview_quietly(user_id, filename):
    """Upload ke baad background mein chalta hai. Fail hone par sirf log karta hai."""
    try:
        ensure_preview(user_id, filename)
    except PreviewUnavailable as error:
        logger.warning("Preview not generated for %s: %s", filename, error)
    except Exception:
        logger.exception("Preview generation crashed for %s", filename)