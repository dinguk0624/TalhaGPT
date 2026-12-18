"""Persistent user notes and RAG indexing."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ..infrastructure.logging import get_logger
from .knowledge import add_text_to_memory

logger = get_logger(__name__)
NOTES_FILE = Path(__file__).resolve().parents[2] / "data" / "notes.txt"

_NOTE_PREFIXES = (
    "şunu not al:",
    "şunu not al",
    "not al:",
    "not al",
    "not tut:",
    "not tut",
    "şunu kaydet:",
    "şunu kaydet",
    "remember:",
    "remember",
    "save this:",
    "save this",
)


def _clean_note(note: str) -> str:
    cleaned = note.strip()
    lowered = cleaned.casefold()
    for prefix in _NOTE_PREFIXES:
        if lowered.startswith(prefix):
            return cleaned[len(prefix) :].strip() or note.strip()
    return cleaned


def save_note(note: str) -> str:
    """Persist a note and index it for semantic retrieval."""
    if not isinstance(note, str) or not note.strip():
        return "[Note Error]: Empty note cannot be saved."

    cleaned_note = _clean_note(note)
    entry = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] -> {cleaned_note}\n"

    try:
        NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
        with NOTES_FILE.open("a", encoding="utf-8") as file:
            file.write(entry)
    except OSError:
        logger.exception("Failed to save note to %s", NOTES_FILE)
        return "[Note Error]: Failed to save note."

    try:
        result = add_text_to_memory(cleaned_note, source="user_note")
    except Exception:
        logger.exception("Note saved, but RAG memory update failed")
        return (
            f"[Note Warning]: Note saved to '{NOTES_FILE}', "
            "but RAG memory could not be updated."
        )

    if not result or "[RAG Error]" in result or "[Error]" in result:
        logger.warning("Note saved, but RAG memory update was unsuccessful: %s", result)
        return (
            f"[Note Warning]: Note saved to '{NOTES_FILE}', "
            "but RAG memory could not be updated."
        )

    return (
        "[Note]: Note saved successfully. "
        "The information was also added to long-term RAG memory."
    )
