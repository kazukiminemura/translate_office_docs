"""Document translation helpers for Word, Excel, PowerPoint, and PDF files."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable, Optional

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader

from .translation_service import TranslationService

ProgressCallback = Callable[[str], None]


def translate_file(
    file_path: Path,
    translator: TranslationService,
    progress: Optional[ProgressCallback] = None,
) -> Path:
    """Dispatch to the correct handler based on file extension."""
    if progress:
        progress(f"Translating {file_path.name} ...")

    suffix = file_path.suffix.lower()
    if suffix == ".docx":
        return _translate_docx(file_path, translator, progress)
    if suffix in {".xlsx", ".xlsm"}:
        return _translate_xlsx(file_path, translator, progress)
    if suffix == ".pptx":
        return _translate_pptx(file_path, translator, progress)
    if suffix == ".pdf":
        return _translate_pdf(file_path, translator, progress)
    if suffix == ".txt":
        return _translate_txt(file_path, translator, progress)

    raise ValueError(f"Unsupported file type: {file_path.suffix}")


def _translate_docx(
    file_path: Path, translator: TranslationService, progress: Optional[ProgressCallback]
) -> Path:
    document = Document(str(file_path))

    _translate_paragraphs(document.paragraphs, translator)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                _translate_paragraphs(cell.paragraphs, translator)

    output_path = file_path.with_name(f"{file_path.stem}_translated{file_path.suffix}")
    document.save(str(output_path))
    if progress:
        progress(f"  Saved {output_path.name}")
    return output_path


def _translate_xlsx(
    file_path: Path, translator: TranslationService, progress: Optional[ProgressCallback]
) -> Path:
    workbook = load_workbook(filename=str(file_path))

    for sheet in workbook.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                value = cell.value
                if not isinstance(value, str):
                    continue
                if value.strip() == "" or value.startswith("="):
                    continue
                translated = translator.translate(value)
                cell.value = _preserve_whitespace(value, translated)

    output_path = file_path.with_name(f"{file_path.stem}_translated{file_path.suffix}")
    workbook.save(str(output_path))
    if progress:
        progress(f"  Saved {output_path.name}")
    return output_path


def _translate_pptx(
    file_path: Path, translator: TranslationService, progress: Optional[ProgressCallback]
) -> Path:
    presentation = Presentation(str(file_path))

    for slide in presentation.slides:
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            text_frame = shape.text_frame
            if text_frame is None:
                continue
            for paragraph in text_frame.paragraphs:
                original = paragraph.text
                if not original or original.strip() == "":
                    continue
                translated = translator.translate(original)
                paragraph.text = _preserve_whitespace(original, translated)

    output_path = file_path.with_name(f"{file_path.stem}_translated{file_path.suffix}")
    presentation.save(str(output_path))
    if progress:
        progress(f"  Saved {output_path.name}")
    return output_path


def _translate_pdf(
    file_path: Path, translator: TranslationService, progress: Optional[ProgressCallback]
) -> Path:
    reader = PdfReader(str(file_path))
    translated_pages: list[str] = []

    for index, page in enumerate(reader.pages, start=1):
        extracted = page.extract_text() or ""
        if extracted.strip():
            translated_text = translator.translate(extracted)
        else:
            translated_text = ""
        translated_pages.append(f"--- Page {index} ---\n{translated_text}\n")

    output_path = file_path.with_name(f"{file_path.stem}_translated.txt")
    output_path.write_text("\n".join(translated_pages), encoding="utf-8")
    if progress:
        progress(f"  Saved {output_path.name}")
    return output_path


def _translate_txt(
    file_path: Path, translator: TranslationService, progress: Optional[ProgressCallback]
) -> Path:
    original_text = _read_text_with_fallbacks(file_path)
    translated = (
        _preserve_whitespace(original_text, translator.translate(original_text))
        if original_text
        else ""
    )

    output_path = file_path.with_name(f"{file_path.stem}_translated{file_path.suffix}")
    output_path.write_text(translated, encoding="utf-8")
    if progress:
        progress(f"  Saved {output_path.name}")
    return output_path


def _translate_paragraphs(paragraphs: Iterable, translator: TranslationService) -> None:
    for paragraph in paragraphs:
        original = paragraph.text
        if not original or original.strip() == "":
            continue
        translated = translator.translate(original)
        paragraph.text = _preserve_whitespace(original, translated)


def _preserve_whitespace(original: str, translated: str) -> str:
    """Keep leading/trailing whitespace to avoid shifting document layout."""
    if not original:
        return translated

    leading = len(original) - len(original.lstrip())
    trailing = len(original) - len(original.rstrip())
    core = translated.strip()
    return f"{original[:leading]}{core}{original[len(original) - trailing:]}"


def _read_text_with_fallbacks(path: Path) -> str:
    """Try a couple of encodings so Shift-JIS style text files still work."""
    encodings = ("utf-8", "utf-8-sig", "cp932", "shift_jis")
    for enc in encodings:
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="ignore")
