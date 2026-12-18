import zipfile

import pypdf

from usta.belge import yaz
from usta.tools import ToolContext, build_registry

METIN = "# Sosyal Beceriler\n\n## Amaç\nÖğrenci göz teması kurar, şarkı söyler.\n\n- Isınma\n- Etkinlik\n"


def test_docx_gecerli_zip_ve_turkce(tmp_path):
    d = tmp_path / "plan.docx"
    yaz(d, METIN)
    with zipfile.ZipFile(d) as z:
        assert z.testzip() is None
        xml = z.read("word/document.xml").decode("utf-8")
    assert "Sosyal Beceriler" in xml and "göz teması" in xml and "Heading1" in xml


def test_pdf_okunur_ve_sayfalanir(tmp_path):
    d = tmp_path / "plan.pdf"
    yaz(d, METIN + "\n" + "\n\n".join(["Uzun bir paragraf cümlesi. " * 20] * 12))
    r = pypdf.PdfReader(str(d))
    assert len(r.pages) >= 2
    assert "Sosyal Beceriler" in r.pages[0].extract_text()


def test_write_file_docx_yolunu_belgeye_yonlendirir(tmp_path):
    reg = build_registry(ToolContext(root=tmp_path))
    reg.call("write_file", {"path": "plan.docx", "content": METIN})
    assert zipfile.is_zipfile(tmp_path / "plan.docx")
