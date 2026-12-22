# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["markitdown[pdf,docx]>=0.1"]
# ///
"""Turn a resume file (PDF, DOCX, TXT, MD) into Markdown.

Usage: uv run read_resume.py FILE OUT.md   (prints the number of characters written)
"""
import sys
from pathlib import Path

from markitdown import MarkItDown


def main() -> None:
    src, out = sys.argv[1], sys.argv[2]
    text = MarkItDown().convert(str(Path(src).expanduser())).text_content
    Path(out).expanduser().parent.mkdir(parents=True, exist_ok=True)
    Path(out).expanduser().write_text(text, encoding="utf-8")
    print(len(text))


if __name__ == "__main__":
    main()
