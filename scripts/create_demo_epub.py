"""Optional helper to create a tiny test EPUB when EbookLib is installed."""
from pathlib import Path
from ebooklib import epub

out = Path(__file__).resolve().parents[1] / "demo.epub"
book = epub.EpubBook()
book.set_identifier("demo-epub-markdown-viewer")
book.set_title("Demo EPUB")
book.set_language("en")
book.add_author("Generated Demo")

c1 = epub.EpubHtml(title="Chapter One", file_name="chap_01.xhtml", lang="en")
c1.content = "<h1>Chapter One</h1><p>This is a small demo chapter.</p><ul><li>Readable preview</li><li>Markdown export</li></ul>"
c2 = epub.EpubHtml(title="Chapter Two", file_name="chap_02.xhtml", lang="en")
c2.content = "<h1>Chapter Two</h1><p>Another chapter with <strong>bold text</strong> and <em>emphasis</em>.</p>"
book.add_item(c1)
book.add_item(c2)
book.toc = (epub.Link("chap_01.xhtml", "Chapter One", "c1"), epub.Link("chap_02.xhtml", "Chapter Two", "c2"))
book.spine = ["nav", c1, c2]
book.add_item(epub.EpubNcx())
book.add_item(epub.EpubNav())
epub.write_epub(str(out), book)
print(out)
