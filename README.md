# EPUB Markdown Viewer

Resizable desktop app for opening EPUB documents, reading them in a GUI, and exporting them to Markdown.

<img width="1289" height="839" alt="grafik" src="https://github.com/user-attachments/assets/fe556da3-fe4c-4000-a65e-31fd85c39c3f" />

Original source / updates: `github.com/zeittresor`

## Features

- Open `.epub` files through a file selector.
- Chapter list with readable HTML preview area.
- Save the current chapter as Markdown.
- Save the whole EPUB as one Markdown document.
- Optional split export: one Markdown file per chapter.
- Scalable PyQt6 layout with splitter panels and readable text zoom.
- Theme support from `themes/*.json`: Light, Dark, Sepia, Ocean, Matrix, Hellfire, Purple.
- Language support from `lang/*.json`: English and German included.
- Project-local `.venv` by default.
- Wheelhouse/offline installation support.
- `uv` preferred when available, pip fallback when not.
- Installer can use a shared Python depot/cache path so large caches do not fill `C:`.

## Quick start on Windows

Run:

```bat
install_windows.bat
```

The installer will:

1. create a project-local `.venv`,
2. prefer packages from `wheelhouse\` when present,
3. use `uv` when available and pip otherwise,
4. ask for an optional shared cache/depot path,
5. start the app when installation succeeds.

To start later:

```bat
run_windows.bat
```

## Build a wheelhouse for offline use

On an internet-connected machine:

```bat
build_wheelhouse_windows.bat
```

Then copy this project folder, including `wheelhouse\`, to the offline machine and run:

```bat
install_offline_windows.bat
```

## Usage

1. Click **Open EPUB...**.
2. Select a chapter from the left panel.
3. Use the zoom control if needed.
4. Click **Save Current Chapter as Markdown...** or **Save Whole EPUB as Markdown...**.
5. Optional: use **Export Split Markdown Folder...** to write one file per chapter.

## Notes

This app intentionally does not try to bypass DRM. It reads normal, unencrypted EPUB files.

## Deutsch

Der **EPUB Markdown Viewer** ist eine skalierbare PyQt6-Desktop-App zum Öffnen von EPUB-Dateien, Anzeigen der Kapitel und Speichern als Markdown.

Funktionen:

- EPUB per Dateiauswahl öffnen.
- Kapitel links auswählen und rechts lesbar anzeigen.
- Aktuelles Kapitel oder komplettes EPUB als Markdown speichern.
- Optionaler Split-Export: ein Markdown-Dokument pro Kapitel.
- Projektlokale `.venv`.
- Wheelhouse-/Offline-Installation.
- `uv` bevorzugt, pip als Fallback.
- Themes und Spracheinstellungen über JSON-Dateien.

Start unter Windows:

```bat
install_windows.bat
```

Später starten:

```bat
run_windows.bat
```
