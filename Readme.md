
## Drag-and-drop Office document translator

This project provides a small desktop app that translates dropped Office documents (Word, Excel, PowerPoint), PDFs, and plain text files into the language you choose. The UI is written with `tkinterdnd2` so you can drag files straight onto the window and let the app generate translated copies beside the originals.

![Application screenshot](assets/ui-preview.png)

### Features
- Drop multiple `.docx`, `.xlsx`, `.xlsm`, `.pptx`, `.pdf`, or `.txt` files at once.
- Choose a target language (Japanese, English, Korean, German, French, Simplified Chinese, Traditional Chinese).
- Uses GoogleTranslator from `deep-translator` for automatic language detection and translation.
- Produces copies with `_translated` appended to the file name. PDF input results in a UTF-8 `.txt` export that keeps a page divider header.

### Prerequisites
- Python 3.10 or newer.
- Windows drag-and-drop support is provided by `tkinterdnd2`; no extra runtime setup is required beyond installing the Python dependencies.

### Setup
```bash
python -m venv .venv
.venv\Scripts\activate  # PowerShell
pip install --upgrade pip
pip install -r requirements.txt
```

### Run the app
```bash
python app.py
```

### Usage notes
- Translation quality depends on the upstream Google web service and requires network access.
- Long documents are chunked automatically to stay below the service request limit.
- Excel formulas (cells beginning with `=`) are left untouched.
- Paragraph-level formatting in Office files is preserved, but complex per-word styling may be flattened.
- PDF support extracts text content only; embedded images or scanned text are not translated.
- TXT support attempts UTF-8/Shift-JIS decoding automatically and writes UTF-8 output.
