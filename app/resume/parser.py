from io import BytesIO
import re


_CONTROL_CHARS_REGEX = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(text: str) -> str:
    # Убираем NUL и управляющие символы, кроме перевода строки/табуляции
    if not text:
        return ""
    return _CONTROL_CHARS_REGEX.sub(" ", text)


def parse_resume_file(file_bytes: bytes, filename: str) -> str:
    name = (filename or "").lower()

    # 1) PDF: попытка извлечения текста через pypdf (чистый Python)
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(file_bytes))
            pages_text = []
            for page in reader.pages:
                try:
                    txt = page.extract_text() or ""
                    pages_text.append(txt)
                except Exception:
                    continue
            text = "\n\n".join(pages_text)
            return _sanitize_text(text)
        except Exception:
            # падение — переходим к простому декодированию
            pass

    # 2) DOCX: попытка извлечения текста через python-docx
    if name.endswith(".docx"):
        try:
            from docx import Document  # type: ignore

            bio = BytesIO(file_bytes)
            doc = Document(bio)
            paragraphs = [p.text or "" for p in doc.paragraphs]
            text = "\n".join(paragraphs)
            return _sanitize_text(text)
        except Exception:
            pass

    # 3) Простой fallback: декодирование текста
    try:
        decoded = file_bytes.decode("utf-8", errors="ignore")
        return _sanitize_text(decoded)
    except Exception:
        return ""


