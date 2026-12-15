
import re
import uuid
import zipfile

from pathlib import Path

import pymupdf
from docx import Document


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DOCUMENT_DIR = DATA_DIR / "documents"

DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_EXTRACTED_TEXT = 1000000
MAX_PDF_PAGES = 500
MAX_CHUNKS = 1500

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".xml",
    ".html",
    ".css",
    ".py",
    ".c",
    ".cpp",
    ".h",
    ".java",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".sql",
    ".cs",
    ".php",
    ".go",
    ".rs"
}


def validate_file(filename, content):

    if not isinstance(content, bytes):
        raise ValueError("Invalid file content.")

    if not content:
        raise ValueError("The file is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 20 MB limit.")

    filename = Path(
        filename.replace("\\", "/")
    ).name

    if not filename or len(filename) > 255:
        raise ValueError("Invalid filename.")

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {extension}"
        )

    return filename, extension


def clean_text(text):

    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(
        r"\n{4,}",
        "\n\n\n",
        text
    )

    return text.strip()


def extract_pdf(file_path):

    sections = []
    total_length = 0

    with pymupdf.open(str(file_path)) as document:

        if document.needs_pass:
            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        if len(document) > MAX_PDF_PAGES:
            raise ValueError(
                "PDF exceeds the 500-page limit."
            )

        for page_number, page in enumerate(
            document,
            start=1
        ):

            text = clean_text(
                page.get_text(sort=True)
            )

            total_length += len(text)

            if total_length > MAX_EXTRACTED_TEXT:
                raise ValueError(
                    "Extracted text exceeds the allowed limit."
                )

            if text:

                sections.append({
                    "page": page_number,
                    "text": text
                })

    return sections


def extract_docx(file_path):

    with zipfile.ZipFile(file_path) as archive:

        entries = archive.infolist()

        if len(entries) > 5000:
            raise ValueError(
                "Word document contains too many entries."
            )

        expanded_size = sum(
            item.file_size for item in entries
        )

        if expanded_size > 100 * 1024 * 1024:
            raise ValueError(
                "Expanded Word document is too large."
            )

    document = Document(str(file_path))

    parts = []

    for paragraph in document.paragraphs:

        if paragraph.text.strip():
            parts.append(paragraph.text)

    for table in document.tables:

        for row in table.rows:

            cells = [
                cell.text.strip()
                for cell in row.cells
            ]

            parts.append(" | ".join(cells))

    text = clean_text(
        "\n\n".join(parts)
    )

    return [{
        "page": None,
        "text": text
    }]


def extract_text_file(file_path):

    content = file_path.read_bytes()

    if content.startswith(
        (b"\xff\xfe", b"\xfe\xff")
    ):

        text = content.decode("utf-16")

    else:

        try:
            text = content.decode("utf-8-sig")

        except UnicodeDecodeError:

            if b"\x00" in content:
                raise ValueError(
                    "Unsupported binary file."
                )

            text = content.decode(
                "cp1252",
                errors="replace"
            )

    return [{
        "page": None,
        "text": clean_text(text)
    }]


def extract_document(file_path):

    file_path = Path(file_path)

    extension = file_path.suffix.lower()

    if extension == ".pdf":

        sections = extract_pdf(file_path)

    elif extension == ".docx":

        sections = extract_docx(file_path)

    else:

        sections = extract_text_file(file_path)

    total_length = sum(
        len(section["text"])
        for section in sections
    )

    if total_length == 0:

        raise ValueError(
            "No readable text was found. "
            "Scanned documents may require OCR."
        )

    if total_length > MAX_EXTRACTED_TEXT:

        raise ValueError(
            "Extracted text exceeds the allowed limit."
        )

    return sections


def split_text(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk configuration.")

    chunks = []
    start = 0

    while start < len(text):

        end = min(
            start + chunk_size,
            len(text)
        )

        if end < len(text):

            minimum = start + chunk_size // 2

            boundary = max(
                text.rfind("\n", minimum, end),
                text.rfind(" ", minimum, end)
            )

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(
            start + 1,
            end - overlap
        )

    return chunks


def create_chunks(sections):

    chunks = []

    for section in sections:

        text_chunks = split_text(
            section["text"]
        )

        for text in text_chunks:

            chunks.append({
                "chunk_index": len(chunks),
                "page": section["page"],
                "text": text
            })

            if len(chunks) > MAX_CHUNKS:

                raise ValueError(
                    "Document contains too many chunks."
                )

    return chunks


def prepare_document(filename, content):

    filename, extension = validate_file(
        filename,
        content
    )

    document_id = uuid.uuid4().hex

    stored_name = document_id + extension

    file_path = DOCUMENT_DIR / stored_name

    try:

        file_path.write_bytes(content)

        sections = extract_document(file_path)

        chunks = create_chunks(sections)

        if not chunks:
            raise ValueError("No document chunks created.")

        return {
            "id": document_id,
            "filename": filename,
            "stored_name": stored_name,
            "file_type": extension,
            "file_size": len(content),
            "chunk_count": len(chunks),
            "chunks": chunks
        }

    except Exception:

        file_path.unlink(missing_ok=True)

        raise
