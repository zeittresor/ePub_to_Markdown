# source/update reference: github.com/zeittresor
"""EPUB loading and Markdown conversion helpers."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable

try:
    from ebooklib import epub, ITEM_DOCUMENT
except Exception:  # pragma: no cover - handled in UI
    epub = None
    ITEM_DOCUMENT = None

try:
    from bs4 import BeautifulSoup
except Exception:  # pragma: no cover - handled in UI
    BeautifulSoup = None

try:
    from markdownify import markdownify as md
except Exception:  # pragma: no cover
    md = None


@dataclass
class Chapter:
    index: int
    title: str
    href: str
    html: str
    markdown: str
    plain_text: str


@dataclass
class EpubDocument:
    path: Path
    title: str
    authors: list[str]
    language: str
    chapters: list[Chapter]


def _require_runtime() -> None:
    missing = []
    if epub is None:
        missing.append("EbookLib")
    if BeautifulSoup is None:
        missing.append("beautifulsoup4")
    if missing:
        raise RuntimeError("Missing dependency/dependencies: " + ", ".join(missing))


def _decode_content(raw: bytes | str) -> str:
    if isinstance(raw, str):
        return raw
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _clean_soup(html: str):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup


def _title_from_soup(soup, fallback: str) -> str:
    for selector in ("h1", "h2", "h3", "title"):
        tag = soup.find(selector)
        if tag:
            text = tag.get_text(" ", strip=True)
            if text:
                return text
    return fallback


def _minimal_html_to_markdown(html: str) -> str:
    """Readable fallback when markdownify is missing."""
    soup = _clean_soup(html)
    for level in range(1, 7):
        for h in soup.find_all(f"h{level}"):
            h.insert_before("\n" + ("#" * level) + " ")
            h.insert_after("\n\n")
    for p in soup.find_all("p"):
        p.insert_after("\n\n")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for li in soup.find_all("li"):
        li.insert_before("\n- ")
    text = soup.get_text()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def html_to_markdown(html: str) -> str:
    if md is None:
        return _minimal_html_to_markdown(html)
    markdown = md(
        html,
        heading_style="ATX",
        bullets="-",
        strip=["script", "style", "noscript"],
    )
    markdown = re.sub(r"[ \t]+\n", "\n", markdown)
    markdown = re.sub(r"\n{4,}", "\n\n\n", markdown)
    return markdown.strip() + "\n"


def _metadata_first(book, key: str, default: str = "") -> str:
    values = book.get_metadata("DC", key)
    if not values:
        return default
    value = values[0][0]
    return str(value).strip() if value else default


def _metadata_many(book, key: str) -> list[str]:
    values = book.get_metadata("DC", key)
    out = []
    for value, _attrs in values:
        text = str(value).strip()
        if text:
            out.append(text)
    return out


def load_epub(path: str | Path) -> EpubDocument:
    _require_runtime()
    epub_path = Path(path)
    book = epub.read_epub(str(epub_path))

    title = _metadata_first(book, "title", epub_path.stem)
    authors = _metadata_many(book, "creator")
    language = _metadata_first(book, "language", "")

    chapters: list[Chapter] = []
    seen: set[str] = set()
    for item in book.get_items_of_type(ITEM_DOCUMENT):
        href = item.get_name() or f"chapter_{len(chapters)+1}.xhtml"
        if href in seen:
            continue
        seen.add(href)
        html = _decode_content(item.get_content())
        soup = _clean_soup(html)
        body = soup.body if soup.body else soup
        body_html = str(body)
        plain = body.get_text("\n", strip=True)
        if not plain:
            continue
        fallback_title = Path(href).stem.replace("_", " ").replace("-", " ").strip().title()
        chapter_title = _title_from_soup(body, fallback_title or f"Chapter {len(chapters)+1}")
        markdown = html_to_markdown(body_html)
        chapters.append(
            Chapter(
                index=len(chapters),
                title=chapter_title,
                href=href,
                html=body_html,
                markdown=markdown,
                plain_text=plain,
            )
        )

    if not chapters:
        raise RuntimeError("No readable XHTML chapters were found in this EPUB.")

    return EpubDocument(path=epub_path, title=title, authors=authors, language=language, chapters=chapters)


def safe_filename(name: str, fallback: str = "chapter") -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]+", "_", name).strip(" ._")
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned[:100] or fallback


def document_to_markdown(doc: EpubDocument) -> str:
    lines = [f"# {doc.title}", ""]
    if doc.authors:
        lines += ["**Author(s):** " + ", ".join(doc.authors), ""]
    if doc.language:
        lines += ["**Language:** " + doc.language, ""]
    lines += [f"**Source EPUB:** `{doc.path.name}`", "", "---", ""]
    for chapter in doc.chapters:
        chapter_md = chapter.markdown.strip()
        if not chapter_md.lstrip().startswith("#"):
            lines += [f"## {chapter.title}", ""]
        lines += [chapter_md, ""]
    return "\n".join(lines).strip() + "\n"


def write_text(path: str | Path, text: str) -> None:
    Path(path).write_text(text, encoding="utf-8", newline="\n")


def export_split(doc: EpubDocument, folder: str | Path) -> list[Path]:
    out_dir = Path(folder)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for chapter in doc.chapters:
        name = f"{chapter.index + 1:03d}_{safe_filename(chapter.title)}.md"
        path = out_dir / name
        text = chapter.markdown
        if not text.lstrip().startswith("#"):
            text = f"# {chapter.title}\n\n" + text
        write_text(path, text)
        written.append(path)
    return written
