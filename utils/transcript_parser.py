import re
import io


def parse_transcript(file_content: bytes, filename: str) -> str:
    """Parse transcript text from various file formats."""
    ext = filename.lower().rsplit(".", 1)[-1]

    if ext == "txt":
        return file_content.decode("utf-8", errors="replace").strip()
    elif ext in ("vtt", "srt"):
        return _strip_timestamps(file_content.decode("utf-8", errors="replace"), ext)
    elif ext == "docx":
        return _parse_docx(file_content)
    else:
        return file_content.decode("utf-8", errors="replace").strip()


def _strip_timestamps(text: str, fmt: str) -> str:
    """Remove VTT/SRT timestamp lines, sequence numbers, and metadata headers."""
    lines = text.split("\n")
    cleaned = []

    # Matches both VTT (00:00:00.000 --> 00:00:00.000) and SRT (00:00:00,000 --> 00:00:00,000)
    timestamp_re = re.compile(
        r"^\d{2}:\d{2}:\d{2}[.,]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[.,]\d{3}"
    )
    sequence_re = re.compile(r"^\d+$")

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line == "WEBVTT":
            continue
        if timestamp_re.match(line):
            continue
        if fmt == "srt" and sequence_re.match(line):
            continue
        cleaned.append(line)

    return "\n".join(cleaned)


def _parse_docx(content: bytes) -> str:
    """Extract paragraph text from a .docx file."""
    from docx import Document

    doc = Document(io.BytesIO(content))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)
