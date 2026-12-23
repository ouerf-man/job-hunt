# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["markitdown[docx]>=0.1", "pypdf>=4", "fonttools"]
# ///
"""Turn a resume file (PDF, DOCX, TXT, MD) into plain text or Markdown.

Usage: uv run read_resume.py FILE OUT.md   (prints the number of characters written)
"""
import sys
from pathlib import Path


def read(src: Path) -> str:
    kind = src.suffix.lower()
    if kind == ".pdf":
        from pypdf import PdfReader

        return "\n".join(p.extract_text() or "" for p in PdfReader(str(src)).pages).strip()
    if kind in (".txt", ".md"):
        return src.read_bytes().decode("utf-8-sig", errors="replace").strip()
    from markitdown import MarkItDown

    return MarkItDown().convert(str(src)).text_content.strip()


def main() -> None:
    out = Path(sys.argv[2]).expanduser()
    text = read(Path(sys.argv[1]).expanduser())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(len(text))


if __name__ == "__main__":
    main()
