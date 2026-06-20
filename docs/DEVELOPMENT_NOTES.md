# Development Notes

## Design goals

- Keep the app beginner-friendly and robust.
- Avoid hard-coded themes where practical; load theme JSON files from `themes/`.
- Keep visible text translatable through `lang/*.json`.
- Prefer PyQt6 for GUI projects.
- Keep `.venv` project-local.
- Support `uv`, pip fallback, and local wheelhouse/offline installation.
- Keep source/update notice visible in Help → About.

## EPUB conversion approach

The app uses EbookLib to read EPUB containers, BeautifulSoup to clean/inspect XHTML, and Markdownify for HTML→Markdown conversion.

If Markdownify is unavailable, the code includes a minimal fallback converter so the app can still export readable text, although formatting quality will be lower.
