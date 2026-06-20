# source/update reference: github.com/zeittresor
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QComboBox,
    QSpinBox,
    QSizePolicy,
    QSplitter,
    QStatusBar,
    QTextBrowser,
    QToolBar,
    QVBoxLayout,
    QWidget,
    QDialog,
    QDialogButtonBox,
    QTextEdit,
)

from . import __version__
from .epub_tools import EpubDocument, document_to_markdown, export_split, load_epub, safe_filename, write_text
from .settings import load_settings, save_settings

ROOT = Path(__file__).resolve().parents[2]
THEMES_DIR = ROOT / "themes"
LANG_DIR = ROOT / "lang"


class Translator:
    def __init__(self, language: str = "en") -> None:
        self.language = language
        self.data: dict[str, str] = {}
        self.load(language)

    def available(self) -> dict[str, str]:
        found = {}
        for path in sorted(LANG_DIR.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                found[path.stem] = data.get("language_name", path.stem)
            except Exception:
                found[path.stem] = path.stem
        return found or {"en": "English"}

    def load(self, language: str) -> None:
        path = LANG_DIR / f"{language}.json"
        if not path.exists():
            path = LANG_DIR / "en.json"
            language = "en"
        try:
            self.data = json.loads(path.read_text(encoding="utf-8"))
            self.language = language
        except Exception:
            self.data = {}
            self.language = "en"

    def t(self, key: str, **kwargs: Any) -> str:
        text = self.data.get(key, key)
        try:
            return text.format(**kwargs)
        except Exception:
            return text


def load_themes() -> dict[str, dict]:
    themes: dict[str, dict] = {}
    for path in sorted(THEMES_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            theme_id = data.get("id", path.stem)
            themes[theme_id] = data
        except Exception:
            continue
    return themes


class AboutDialog(QDialog):
    def __init__(self, t: Translator, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t.t("about_title"))
        self.resize(640, 420)
        layout = QVBoxLayout(self)
        text = QTextEdit(self)
        text.setReadOnly(True)
        text.setPlainText(t.t("about_text", version=__version__))
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, self)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = load_settings()
        self.t = Translator(self.settings.get("language", "en"))
        self.themes = load_themes()
        self.doc: EpubDocument | None = None
        self.current_chapter_index = -1
        self._base_font_size = 11

        self.setWindowTitle(self.t.t("app_title"))
        self.resize(1280, 800)
        self.setMinimumSize(850, 560)

        self._build_ui()
        self._populate_language_combo()
        self._populate_theme_combo()
        self._apply_theme(self.settings.get("theme", "dark"))
        self.zoom_spin.setValue(int(self.settings.get("zoom", 100)))
        self._apply_zoom()
        self._retranslate()

    def _build_ui(self) -> None:
        self.toolbar = QToolBar("Main", self)
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        self.open_action = QAction(self)
        self.save_chapter_action = QAction(self)
        self.save_book_action = QAction(self)
        self.export_split_action = QAction(self)
        self.about_action = QAction(self)

        self.open_action.triggered.connect(self.open_epub)
        self.save_chapter_action.triggered.connect(self.save_current_chapter)
        self.save_book_action.triggered.connect(self.save_whole_book)
        self.export_split_action.triggered.connect(self.export_split_folder)
        self.about_action.triggered.connect(self.show_about)

        self.toolbar.addAction(self.open_action)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.save_chapter_action)
        self.toolbar.addAction(self.save_book_action)
        self.toolbar.addAction(self.export_split_action)
        self.toolbar.addSeparator()

        self.lang_label = QLabel(self)
        self.lang_combo = QComboBox(self)
        self.lang_combo.currentIndexChanged.connect(self._language_changed)
        self.toolbar.addWidget(self.lang_label)
        self.toolbar.addWidget(self.lang_combo)

        self.theme_label = QLabel(self)
        self.theme_combo = QComboBox(self)
        self.theme_combo.currentIndexChanged.connect(self._theme_changed)
        self.toolbar.addWidget(self.theme_label)
        self.toolbar.addWidget(self.theme_combo)

        self.zoom_label = QLabel(self)
        self.zoom_spin = QSpinBox(self)
        self.zoom_spin.setRange(60, 220)
        self.zoom_spin.setSingleStep(5)
        self.zoom_spin.setSuffix(" %")
        self.zoom_spin.valueChanged.connect(self._zoom_changed)
        self.toolbar.addWidget(self.zoom_label)
        self.toolbar.addWidget(self.zoom_spin)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.about_action)

        root = QWidget(self)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(8, 8, 8, 8)

        self.meta_label = QLabel(self)
        self.meta_label.setWordWrap(True)
        self.meta_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        outer.addWidget(self.meta_label)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        outer.addWidget(self.splitter, 1)

        left = QWidget(self)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        self.chapter_label = QLabel(self)
        self.chapter_list = QListWidget(self)
        self.chapter_list.currentRowChanged.connect(self._chapter_selected)
        left_layout.addWidget(self.chapter_label)
        left_layout.addWidget(self.chapter_list, 1)
        self.splitter.addWidget(left)

        right = QWidget(self)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        self.view_label = QLabel(self)
        self.view = QTextBrowser(self)
        self.view.setOpenExternalLinks(True)
        self.view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_layout.addWidget(self.view_label)
        right_layout.addWidget(self.view, 1)
        self.splitter.addWidget(right)
        self.splitter.setSizes([330, 950])

        bottom = QHBoxLayout()
        self.open_button = QPushButton(self)
        self.save_chapter_button = QPushButton(self)
        self.save_book_button = QPushButton(self)
        self.export_split_button = QPushButton(self)
        self.open_button.clicked.connect(self.open_epub)
        self.save_chapter_button.clicked.connect(self.save_current_chapter)
        self.save_book_button.clicked.connect(self.save_whole_book)
        self.export_split_button.clicked.connect(self.export_split_folder)
        bottom.addWidget(self.open_button)
        bottom.addStretch(1)
        bottom.addWidget(self.save_chapter_button)
        bottom.addWidget(self.save_book_button)
        bottom.addWidget(self.export_split_button)
        outer.addLayout(bottom)

        self.setCentralWidget(root)
        self.status = QStatusBar(self)
        self.setStatusBar(self.status)

    def _populate_language_combo(self) -> None:
        self.lang_combo.blockSignals(True)
        self.lang_combo.clear()
        for code, name in self.t.available().items():
            self.lang_combo.addItem(name, code)
        idx = self.lang_combo.findData(self.t.language)
        self.lang_combo.setCurrentIndex(max(idx, 0))
        self.lang_combo.blockSignals(False)

    def _populate_theme_combo(self) -> None:
        self.theme_combo.blockSignals(True)
        self.theme_combo.clear()
        for theme_id, data in sorted(self.themes.items(), key=lambda kv: kv[1].get("display_name", kv[0])):
            self.theme_combo.addItem(data.get("display_name", theme_id), theme_id)
        idx = self.theme_combo.findData(self.settings.get("theme", "dark"))
        self.theme_combo.setCurrentIndex(max(idx, 0))
        self.theme_combo.blockSignals(False)

    def _retranslate(self) -> None:
        self.setWindowTitle(self.t.t("app_title"))
        self.open_action.setText(self.t.t("open_epub"))
        self.save_chapter_action.setText(self.t.t("save_chapter"))
        self.save_book_action.setText(self.t.t("save_book"))
        self.export_split_action.setText(self.t.t("export_split"))
        self.about_action.setText(self.t.t("about"))
        self.lang_label.setText("  " + self.t.t("language") + ": ")
        self.theme_label.setText("  " + self.t.t("theme") + ": ")
        self.zoom_label.setText("  " + self.t.t("zoom") + ": ")
        self.chapter_label.setText(self.t.t("chapters"))
        self.view_label.setText(self.t.t("preview"))
        self.open_button.setText(self.t.t("open_epub"))
        self.save_chapter_button.setText(self.t.t("save_chapter"))
        self.save_book_button.setText(self.t.t("save_book"))
        self.export_split_button.setText(self.t.t("export_split"))
        self.open_button.setToolTip(self.t.t("tip_open"))
        self.save_chapter_button.setToolTip(self.t.t("tip_save_chapter"))
        self.save_book_button.setToolTip(self.t.t("tip_save_book"))
        self.export_split_button.setToolTip(self.t.t("tip_export_split"))
        self.chapter_list.setToolTip(self.t.t("tip_chapters"))
        self.view.setToolTip(self.t.t("tip_preview"))
        self._update_meta()
        if self.doc is None:
            self.view.setHtml(self._empty_html())
            self.status.showMessage(self.t.t("ready"))

    def _empty_html(self) -> str:
        return f"""
        <html><body>
        <h1>{self.t.t('welcome_title')}</h1>
        <p>{self.t.t('welcome_text')}</p>
        <ul>
            <li>{self.t.t('welcome_step_1')}</li>
            <li>{self.t.t('welcome_step_2')}</li>
            <li>{self.t.t('welcome_step_3')}</li>
        </ul>
        </body></html>
        """

    def _language_changed(self) -> None:
        code = self.lang_combo.currentData()
        if not code:
            return
        self.t.load(code)
        self.settings["language"] = code
        save_settings(self.settings)
        self._retranslate()

    def _theme_changed(self) -> None:
        theme_id = self.theme_combo.currentData()
        if theme_id:
            self._apply_theme(theme_id)
            self.settings["theme"] = theme_id
            save_settings(self.settings)

    def _zoom_changed(self) -> None:
        self.settings["zoom"] = int(self.zoom_spin.value())
        save_settings(self.settings)
        self._apply_zoom()

    def _apply_zoom(self) -> None:
        pct = max(60, min(220, self.zoom_spin.value()))
        size = max(8, int(self._base_font_size * pct / 100))
        font = QFont()
        font.setPointSize(size)
        self.view.setFont(font)
        self.chapter_list.setFont(font)

    def _apply_theme(self, theme_id: str) -> None:
        data = self.themes.get(theme_id) or self.themes.get("dark")
        if not data:
            self.setStyleSheet("")
            return
        self.setStyleSheet(data.get("qss", ""))
        idx = self.theme_combo.findData(theme_id)
        if idx >= 0 and self.theme_combo.currentIndex() != idx:
            self.theme_combo.blockSignals(True)
            self.theme_combo.setCurrentIndex(idx)
            self.theme_combo.blockSignals(False)

    def _update_meta(self) -> None:
        if not self.doc:
            self.meta_label.setText(self.t.t("no_document_loaded"))
            return
        authors = ", ".join(self.doc.authors) if self.doc.authors else self.t.t("unknown_author")
        language = self.doc.language or self.t.t("unknown_language")
        self.meta_label.setText(
            self.t.t(
                "meta_loaded",
                title=self.doc.title,
                authors=authors,
                language=language,
                chapters=len(self.doc.chapters),
                path=str(self.doc.path),
            )
        )

    def open_epub(self) -> None:
        start = self.settings.get("last_open_dir") or str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, self.t.t("select_epub"), start, "EPUB (*.epub);;All files (*.*)")
        if not path:
            return
        try:
            self.status.showMessage(self.t.t("loading"))
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            doc = load_epub(path)
        except Exception as exc:
            QMessageBox.critical(self, self.t.t("error"), self.t.t("open_failed", error=str(exc)))
            return
        finally:
            QApplication.restoreOverrideCursor()

        self.doc = doc
        self.current_chapter_index = -1
        self.settings["last_open_dir"] = str(Path(path).parent)
        save_settings(self.settings)
        self.chapter_list.clear()
        for chapter in doc.chapters:
            item = QListWidgetItem(f"{chapter.index + 1:03d}  {chapter.title}")
            item.setToolTip(chapter.href)
            self.chapter_list.addItem(item)
        self._update_meta()
        self.chapter_list.setCurrentRow(0)
        self.status.showMessage(self.t.t("loaded", chapters=len(doc.chapters)))

    def _chapter_selected(self, row: int) -> None:
        if not self.doc or row < 0 or row >= len(self.doc.chapters):
            return
        self.current_chapter_index = row
        chapter = self.doc.chapters[row]
        self.view.setHtml(chapter.html)
        self.status.showMessage(self.t.t("chapter_selected", title=chapter.title))

    def _current_chapter(self):
        if not self.doc or self.current_chapter_index < 0:
            QMessageBox.information(self, self.t.t("no_chapter_title"), self.t.t("no_chapter_text"))
            return None
        return self.doc.chapters[self.current_chapter_index]

    def save_current_chapter(self) -> None:
        chapter = self._current_chapter()
        if chapter is None:
            return
        assert self.doc is not None
        start_dir = self.settings.get("last_export_dir") or str(self.doc.path.parent)
        default = Path(start_dir) / f"{safe_filename(chapter.title)}.md"
        path, _ = QFileDialog.getSaveFileName(self, self.t.t("save_chapter_dialog"), str(default), "Markdown (*.md);;Text (*.txt);;All files (*.*)")
        if not path:
            return
        text = chapter.markdown
        if not text.lstrip().startswith("#"):
            text = f"# {chapter.title}\n\n" + text
        try:
            write_text(path, text)
        except Exception as exc:
            QMessageBox.critical(self, self.t.t("error"), self.t.t("save_failed", error=str(exc)))
            return
        self.settings["last_export_dir"] = str(Path(path).parent)
        save_settings(self.settings)
        self.status.showMessage(self.t.t("saved", path=path))

    def save_whole_book(self) -> None:
        if not self.doc:
            QMessageBox.information(self, self.t.t("no_document_title"), self.t.t("no_document_text"))
            return
        start_dir = self.settings.get("last_export_dir") or str(self.doc.path.parent)
        default = Path(start_dir) / f"{safe_filename(self.doc.title, self.doc.path.stem)}.md"
        path, _ = QFileDialog.getSaveFileName(self, self.t.t("save_book_dialog"), str(default), "Markdown (*.md);;Text (*.txt);;All files (*.*)")
        if not path:
            return
        try:
            write_text(path, document_to_markdown(self.doc))
        except Exception as exc:
            QMessageBox.critical(self, self.t.t("error"), self.t.t("save_failed", error=str(exc)))
            return
        self.settings["last_export_dir"] = str(Path(path).parent)
        save_settings(self.settings)
        self.status.showMessage(self.t.t("saved", path=path))

    def export_split_folder(self) -> None:
        if not self.doc:
            QMessageBox.information(self, self.t.t("no_document_title"), self.t.t("no_document_text"))
            return
        start_dir = self.settings.get("last_export_dir") or str(self.doc.path.parent)
        folder = QFileDialog.getExistingDirectory(self, self.t.t("select_export_folder"), start_dir)
        if not folder:
            return
        try:
            written = export_split(self.doc, folder)
        except Exception as exc:
            QMessageBox.critical(self, self.t.t("error"), self.t.t("save_failed", error=str(exc)))
            return
        self.settings["last_export_dir"] = folder
        save_settings(self.settings)
        self.status.showMessage(self.t.t("split_saved", count=len(written), folder=folder))

    def show_about(self) -> None:
        AboutDialog(self.t, self).exec()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("EPUB Markdown Viewer")
    app.setOrganizationName("zeittresor")
    window = MainWindow()
    window.show()
    return app.exec()
