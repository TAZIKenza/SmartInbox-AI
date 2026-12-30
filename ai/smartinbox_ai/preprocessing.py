
import re
import unicodedata

from langdetect import detect, LangDetectException


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = "".join(
        ch for ch in text
        if ch in "\n\t" or unicodedata.category(ch)[0] != "C"
    )
    return re.sub(r"\s+", " ", text).strip()


def detect_language(text: str) -> str:
    if re.search(r"[\u0600-\u06FF]", text) and re.search(r"[A-Za-zÀ-ÿ]", text):
        return "mixed"

    if re.search(r"[\u0600-\u06FF]", text):
        return "ar"

    try:
        lang = detect(text)
        return lang if lang in {"fr", "en", "ar"} else "unknown"
    except LangDetectException:
        return "unknown"
