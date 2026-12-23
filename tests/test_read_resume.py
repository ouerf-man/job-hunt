import zipfile
from pathlib import Path

from read_resume import read


def test_text_files_keep_accents(tmp_path):
    f = tmp_path / "cv.txt"
    f.write_bytes("\ufeffChargée de communication".encode("utf-8"))
    assert read(f) == "Chargée de communication"


def test_word_and_pdf(tmp_path):
    from pypdf import PdfWriter

    ns = "http://schemas.openxmlformats.org"
    with zipfile.ZipFile(tmp_path / "cv.docx", "w") as z:
        z.writestr("[Content_Types].xml", f'<Types xmlns="{ns}/package/2006/content-types"><Default Extension="rels" ContentType='
                   '"application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType='
                   '"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'<Relationships xmlns="{ns}/package/2006/relationships"><Relationship Id="r1" Type='
                   f'"{ns}/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<w:document xmlns:w="{ns}/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
                   "Marketing manager, SEO and Google Ads</w:t></w:r></w:p></w:body></w:document>")
    assert "Google Ads" in read(tmp_path / "cv.docx")
    w = PdfWriter()
    w.add_blank_page(200, 200)
    w.write(tmp_path / "scan.pdf")
    assert read(tmp_path / "scan.pdf") == ""  # a scan has no text: setup then reads it as images
