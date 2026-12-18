"""Yazdırılabilir belge çıktısı (.docx, .pdf). Yalnız standart kütüphane: kurulum gerektirmez.

Girdi basit işaretlemedir: `# Başlık`, `## Alt başlık`, `- madde`, boş satırla ayrılan paragraflar.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

FORMATS = (".docx", ".pdf")


def _bloklar(text: str) -> list[tuple[str, str]]:
    """('h1'|'h2'|'li'|'p', metin) listesi."""
    out: list[tuple[str, str]] = []
    para: list[str] = []

    def flush() -> None:
        if para:
            out.append(("p", " ".join(para)))
            para.clear()

    for raw in text.splitlines():
        line = raw.rstrip()
        s = line.strip()
        if not s:
            flush()
        elif m := re.match(r"(#{1,3})\s+(.*)", s):
            flush()
            out.append(("h1" if len(m.group(1)) == 1 else "h2", _duz(m.group(2))))
        elif m := re.match(r"(?:[-*•]|\d+[.)])\s+(.*)", s):
            flush()
            out.append(("li", _duz(m.group(1))))
        else:
            para.append(_duz(s))
    flush()
    return out


def _duz(s: str) -> str:
    """Satır içi işaretleri (**kalın**, `kod`) sade metne indirir."""
    return re.sub(r"[*_`]{1,3}", "", s)


def _docx(blocks: list[tuple[str, str]], dest: Path) -> None:
    def para(kind: str, text: str) -> str:
        t = escape(text)
        if kind == "li":
            t = "• " + t
        ppr = {
            "h1": '<w:pPr><w:pStyle w:val="Heading1"/></w:pPr>',
            "h2": '<w:pPr><w:pStyle w:val="Heading2"/></w:pPr>',
            "li": '<w:pPr><w:ind w:left="567" w:hanging="283"/></w:pPr>',
        }.get(kind, "")
        return f'<w:p>{ppr}<w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>'

    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    body = "".join(para(k, t) for k, t in blocks)
    document = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>{body}'
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" '
        'w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>'
    )
    styles = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {ns}>'
        '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" '
        'w:cs="Calibri"/><w:sz w:val="24"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
        '<w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
        "</w:docDefaults>"
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/>'
        "</w:style>"
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/>'
        '<w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120"/>'
        '</w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/>'
        '<w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/>'
        '</w:pPr><w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style></w:styles>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-'
        'officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-'
        'officedocument.wordprocessingml.styles+xml"/></Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/styles" Target="styles.xml"/></Relationships>'
    )
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/_rels/document.xml.rels", doc_rels)


# PDF: Helvetica (yazı tipi gömmeden). Türkçe harfler Differences ile adlandırılmış glifler.
_TR = {
    "Ğ": "Gbreve", "ğ": "gbreve", "Ş": "Scedilla", "ş": "scedilla",
    "İ": "Idotaccent", "ı": "dotlessi",
}  # fmt: skip
_CODES = {ch: 128 + i for i, ch in enumerate(_TR)}
_W, _H, _MARGIN = 595, 842, 57


def _en(s: str) -> bytes:
    out = bytearray()
    for ch in s:
        if ch in _CODES:
            out.append(_CODES[ch])
        elif ord(ch) < 128:
            out.append(ord(ch))
        else:
            try:
                out.append(ch.encode("cp1252")[0])
            except UnicodeEncodeError:
                out.append(ord("?"))
    return bytes(out)


def _kacis(b: bytes) -> bytes:
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _genislik(s: str, size: float) -> float:
    """Helvetica için kaba ama tutucu genişlik (kaydırma payı bırakır)."""
    w = 0.0
    for ch in s:
        if ch == " " or ch in "il.,;:'|!ıfjt":
            w += 0.30
        elif ch in "mwMW":
            w += 0.83
        elif ch.isupper() or ch.isdigit():
            w += 0.64
        else:
            w += 0.54
    return w * size


def _sar(text: str, size: float, width: float) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        while _genislik(word, size) > width and len(word) > 1:  # taşan uzun sözcüğü kır
            k = len(word)
            while k > 1 and _genislik(word[:k], size) > width:
                k -= 1
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[:k])
            word = word[k:]
        trial = f"{cur} {word}".strip()
        if cur and _genislik(trial, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines or [""]


def _pdf(blocks: list[tuple[str, str]], dest: Path) -> None:
    style = {"h1": (20, True, 14), "h2": (15, True, 10), "li": (12, False, 4), "p": (12, False, 8)}
    pages: list[list[bytes]] = [[]]
    y = _H - _MARGIN
    for kind, text in blocks:
        size, bold, gap = style[kind]
        indent = 18 if kind == "li" else 0
        lead = size * 1.4
        lines = _sar(text, size, _W - 2 * _MARGIN - indent - (10 if kind == "li" else 0))
        y -= gap if kind in ("h1", "h2") else 0
        for i, line in enumerate(lines):
            if y - lead < _MARGIN:
                pages.append([])
                y = _H - _MARGIN
            y -= lead
            font = "F2" if bold else "F1"
            x = _MARGIN + indent + (10 if kind == "li" else 0)
            if kind == "li" and i == 0:
                pages[-1].append(b"BT /F1 %g Tf %g %g Td (-) Tj ET" % (size, _MARGIN + indent, y))
            pages[-1].append(
                b"BT /%s %g Tf %g %g Td (%s) Tj ET" % (font.encode(), size, x, y, _kacis(_en(line)))
            )
        y -= gap if kind not in ("h1", "h2") else 4

    diffs = " ".join(f"{c} /{g}" for ch, g in _TR.items() for c in [_CODES[ch]])
    objs: list[bytes] = []  # 1-tabanlı numara = indeks+1

    def add(b: bytes) -> int:
        objs.append(b)
        return len(objs)

    add(b"<< /Type /Catalog /Pages 2 0 R >>")
    add(b"")  # Pages, sonra doldurulur
    enc = add(
        b"<< /Type /Encoding /BaseEncoding /WinAnsiEncoding /Differences [%s] >>" % diffs.encode()
    )
    f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding %d 0 R >>" % enc)
    f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding %d 0 R >>" % enc)
    kids: list[int] = []
    for ops in pages:
        stream = b"\n".join(ops)
        c = add(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
        kids.append(
            add(
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R "
                b"/Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> >>" % (_W, _H, c, f1, f2)
            )
        )
    objs[1] = b"<< /Type /Pages /Count %d /Kids [%s] >>" % (
        len(kids),
        b" ".join(b"%d 0 R" % k for k in kids),
    )
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (n, body)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    dest.write_bytes(bytes(out))


def yaz(dest: Path, content: str) -> int:
    """Uzantıya göre .docx ya da .pdf yazar; blok sayısını döndürür."""
    ext = dest.suffix.lower()
    if ext not in FORMATS:
        raise ValueError(f"desteklenen biçimler: {', '.join(FORMATS)}")
    blocks = _bloklar(content)
    if not blocks:
        raise ValueError("içerik boş")
    dest.parent.mkdir(parents=True, exist_ok=True)
    (_docx if ext == ".docx" else _pdf)(blocks, dest)
    return len(blocks)
