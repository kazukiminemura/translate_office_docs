"""Desktop drag-and-drop translator for Office documents and PDFs."""

from __future__ import annotations

import threading
import traceback
from pathlib import Path
from queue import Queue, Empty
from typing import Iterable, Tuple

import tkinter as tk
from tkinter import ttk, messagebox

from tkinterdnd2 import DND_FILES, TkinterDnD

from src.document_processors import translate_file
from src.translation_service import TranslationService


LANGUAGE_CHOICES: Tuple[Tuple[str, str], ...] = (
    ("Japanese", "ja"),
    ("English", "en"),
    ("Korean", "ko"),
    ("German", "de"),
    ("French", "fr"),
    ("Chinese (Simplified)", "zh-CN"),
    ("Chinese (Traditional)", "zh-TW"),
)


class TranslatorApp(TkinterDnD.Tk):
    """Primary application window."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Office Doc Translator")
        self.geometry("620x480")
        self.minsize(520, 420)

        self._log_queue: "Queue[str]" = Queue()
        self._current_worker: threading.Thread | None = None

        self._build_widgets()
        self.after(100, self._drain_log_queue)

    def _build_widgets(self) -> None:
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Target language", font=("Segoe UI", 11, "bold")).pack(
            anchor=tk.W
        )

        self._language_label_var = tk.StringVar(value=LANGUAGE_CHOICES[0][0])
        lang_combo = ttk.Combobox(
            main_frame,
            state="readonly",
            values=[label for label, _code in LANGUAGE_CHOICES],
            font=("Segoe UI", 11),
            textvariable=self._language_label_var,
        )
        lang_combo.current(0)
        lang_combo.bind("<<ComboboxSelected>>", self._on_language_selected)
        lang_combo.pack(anchor=tk.W, pady=(0, 12))
        self._lang_combo = lang_combo
        self._language_code = LANGUAGE_CHOICES[0][1]

        drop_frame = ttk.Frame(main_frame, padding=40, relief=tk.RIDGE)
        drop_frame.pack(fill=tk.BOTH, expand=False)
        drop_frame.drop_target_register(DND_FILES)
        drop_frame.dnd_bind("<<Drop>>", self._handle_drop)

        drop_label = ttk.Label(
            drop_frame,
            text="\nDrop Word / Excel / PowerPoint / PDF / TXT files here\n",
            anchor=tk.CENTER,
            font=("Segoe UI", 11),
        )
        drop_label.pack(fill=tk.BOTH, expand=True)
        self._drop_frame = drop_frame

        ttk.Label(main_frame, text="Activity log", font=("Segoe UI", 11, "bold")).pack(
            anchor=tk.W, pady=(18, 6)
        )

        self._log_widget = tk.Text(
            main_frame,
            height=10,
            state=tk.DISABLED,
            wrap=tk.WORD,
            font=("Consolas", 10),
        )
        self._log_widget.pack(fill=tk.BOTH, expand=True)

    def _on_language_selected(self, _event: tk.Event) -> None:
        idx = self._lang_combo.current()
        language_label, language_code = LANGUAGE_CHOICES[idx]
        self._language_code = language_code
        self._log(f"Target language set to {language_label} ({language_code}).")

    def _handle_drop(self, event: tk.Event) -> None:
        paths = [Path(p) for p in self.tk.splitlist(event.data)]
        valid_paths = [p for p in paths if p.exists()]
        missing = [p for p in paths if not p.exists()]

        for missing_path in missing:
            self._log(f"Warning: file not found: {missing_path}")

        if not valid_paths:
            return

        if self._current_worker and self._current_worker.is_alive():
            messagebox.showinfo(
                "Translator busy",
                "Another translation is already running. Please wait for it to finish.",
            )
            return

        self._log(
            f"Starting translation for {len(valid_paths)} file(s) "
            f"-> target '{self._selected_language_code()}'."
        )
        self._current_worker = threading.Thread(
            target=self._process_files, args=(tuple(valid_paths),), daemon=True
        )
        self._current_worker.start()

    def _selected_language_code(self) -> str:
        return self._language_code

    def _process_files(self, paths: Iterable[Path]) -> None:
        translator = TranslationService(target_language=self._selected_language_code())
        for path in paths:
            try:
                translate_file(path, translator, progress=self._log)
            except Exception as exc:  # noqa: BLE001
                self._log(f"Failed to translate {path.name}: {exc}")
                self._log(traceback.format_exc())
        self._log("All tasks complete.\n")

    def _log(self, message: str) -> None:
        self._log_queue.put(message)

    def _drain_log_queue(self) -> None:
        try:
            while True:
                message = self._log_queue.get_nowait()
                self._append_log(message)
        except Empty:
            pass
        finally:
            self.after(150, self._drain_log_queue)

    def _append_log(self, message: str) -> None:
        widget = self._log_widget
        widget.configure(state=tk.NORMAL)
        widget.insert(tk.END, message + "\n")
        widget.see(tk.END)
        widget.configure(state=tk.DISABLED)


if __name__ == "__main__":
    app = TranslatorApp()
    try:
        app.mainloop()
    except KeyboardInterrupt:
        pass
