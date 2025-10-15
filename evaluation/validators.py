"""
Handles project submission validation and file preparation.

Validates Google Drive folder structure (4 required files), downloads contents,
extracts text/code, and concatenates them into a single `.txt` file stored in
`/evaluation/tmp/` for later batch evaluation by Airflow.
"""

import os
import re
import shutil
import datetime
import json
from docx import Document
import gdown

# ---------- CONFIG ----------
TMP_DIR = os.path.join(os.path.dirname(__file__), "tmp")
REQUIRED_FILES = [
    "EDA.ipynb",
    "preprocessing.ipynb",
    "modelingevaluation.ipynb",
    "documentation.docx",
]
# ----------------------------


def extract_ipynb_code(file_path):
    """Extract code cells from a downloaded ipynb file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        code = ""
        for cell in data.get("cells", []):
            if cell.get("cell_type") == "code":
                code += "".join(cell.get("source", [])) + "\n\n"
        return code
    except Exception as e:
        return f"# Error reading notebook {file_path}: {e}\n"


def extract_docx_text(file_path):
    """Extract text from a .docx file."""
    try:
        doc = Document(file_path)
        return "\n".join([p.text for p in doc.paragraphs])
    except Exception as e:
        return f"[Error reading DOCX: {e}]"


def list_all_drive_files(folder_id):
    """
    Lists all files within a Drive folder and its immediate subfolders.
    Falls back gracefully if subfolder listing fails.
    """
    try:
        file_list = gdown.list_files(folder_id)
        if not file_list:
            return []
        all_files = []
        for f in file_list:
            # If it's a subfolder, dive one level deep
            if f["mimeType"] == "application/vnd.google-apps.folder":
                try:
                    sub_files = gdown.list_files(f["id"])
                    all_files.extend(sub_files)
                except Exception:
                    pass
            else:
                all_files.append(f)
        return all_files
    except Exception:
        return []


def download_and_validate_drive_folder(drive_link, submission_id):
    """
    Validates a Google Drive link or folder to ensure it contains exactly
    the 4 required project files. Downloads them into tmp/<submission_id>/,
    concatenates their contents, and saves as <timestamp>---<submission_id>.txt
    under /evaluation/tmp/.
    Returns (ok, msg, downloaded_files, tmp_subdir).
    """
    os.makedirs(TMP_DIR, exist_ok=True)

    # --- Extract folder ID ---
    match = re.search(r"drive/folders/([a-zA-Z0-9_-]+)", drive_link)
    if not match:
        # Sometimes links are shared in open?id= format
        match = re.search(r"open\?id=([a-zA-Z0-9_-]+)", drive_link)
    if not match:
        return False, "Invalid Google Drive link format.", None, None

    folder_id = match.group(1)

    # --- Setup temp directory ---
    tmp_subdir = os.path.join(TMP_DIR, submission_id)
    if os.path.exists(tmp_subdir):
        shutil.rmtree(tmp_subdir)
    os.makedirs(tmp_subdir, exist_ok=True)

    try:
        # --- List all files (allow one nested subfolder) ---
        file_list = list_all_drive_files(folder_id)
        if not file_list:
            return False, "Drive folder is empty or inaccessible.", None, tmp_subdir

        # --- Normalize filenames ---
        normalized_files = {f["title"].strip().lower(): f for f in file_list}
        required_lower = [x.lower() for x in REQUIRED_FILES]

        found = [f for f in normalized_files.keys() if f in required_lower]
        extra = [f for f in normalized_files.keys() if f not in required_lower]

        if len(found) < 4:
            return (
                False,
                f"Missing required files. Found: {found}, Expected: {REQUIRED_FILES}",
                None,
                tmp_subdir,
            )

        if len(found) > 4 or len(extra) > 0:
            return (
                False,
                f"Extra or unexpected files found: {extra}. Only {REQUIRED_FILES} allowed.",
                None,
                tmp_subdir,
            )

        # --- Download all four required files ---
        downloaded = {}
        for fname in REQUIRED_FILES:
            fid = normalized_files[fname.lower()]["id"]
            local_path = os.path.join(tmp_subdir, fname)
            gdown.download(id=fid, output=local_path, quiet=True)
            downloaded[fname] = local_path

        # --- Concatenate content ---
        full_text = ""
        for fname in REQUIRED_FILES:
            fpath = downloaded.get(fname)
            if not fpath:
                continue
            full_text += f"\n\n=== {fname.upper()} ===\n"
            if fname.endswith(".ipynb"):
                full_text += extract_ipynb_code(fpath)
            elif fname.endswith(".docx"):
                full_text += extract_docx_text(fpath)

        # --- Save concatenated text for later evaluation ---
        timestamp = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
        out_filename = f"{timestamp}---{submission_id}.txt"
        out_path = os.path.join(TMP_DIR, out_filename)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(full_text)

        return True, "Validation successful and saved for nightly evaluation.", list(downloaded.values()), tmp_subdir

    except Exception as e:
        return False, f"Drive validation failed: {e}", None, tmp_subdir

