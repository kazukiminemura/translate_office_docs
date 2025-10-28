"""Utilities for translating text content with caching and chunking support."""

from __future__ import annotations

import threading
from typing import Iterable, List

from deep_translator import GoogleTranslator


class TranslationService:
    """Wraps the GoogleTranslator with caching and chunking safeguards."""

    _max_chunk_size = 4500  # Google free web endpoint caps requests around 5000 chars.

    def __init__(self, target_language: str) -> None:
        self._target = target_language
        self._translator = GoogleTranslator(source="auto", target=target_language)
        self._cache: dict[str, str] = {}
        self._lock = threading.Lock()

    @property
    def target_language(self) -> str:
        return self._target

    def translate(self, text: str) -> str:
        """Translate the supplied text, preserving empty content."""
        if not text:
            return text

        normalized = text.strip()
        if not normalized:
            # Preserve pure whitespace blocks to avoid formatting shifts.
            return text

        with self._lock:
            cached = self._cache.get(normalized)
        if cached is not None:
            return cached

        translated = self._translate_impl(normalized)
        with self._lock:
            self._cache[normalized] = translated
        return translated

    def _translate_impl(self, text: str) -> str:
        if len(text) <= self._max_chunk_size:
            return self._translator.translate(text)

        chunks: Iterable[str] = _split_text(text, self._max_chunk_size)
        translated_parts: List[str] = []
        for chunk in chunks:
            translated_parts.append(self._translator.translate(chunk))
        return "".join(translated_parts)


def _split_text(text: str, max_size: int) -> Iterable[str]:
    """Split text into manageable chunks that respect newline boundaries when possible."""
    start = 0
    length = len(text)
    while start < length:
        end = min(start + max_size, length)
        if end == length:
            yield text[start:end]
            break

        # Try to break on newline
        newline_idx = text.rfind("\n", start, end)
        if newline_idx != -1 and newline_idx + 1 > start:
            yield text[start : newline_idx + 1]
            start = newline_idx + 1
            continue

        # Fallback to last space to avoid cutting words mid-way.
        space_idx = text.rfind(" ", start, end)
        if space_idx != -1 and space_idx + 1 > start:
            yield text[start : space_idx + 1]
            start = space_idx + 1
            continue

        # Nothing sensible found; hard cut.
        yield text[start:end]
        start = end

