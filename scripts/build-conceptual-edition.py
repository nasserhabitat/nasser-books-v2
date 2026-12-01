#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build publication-grade TXT, styled DOCX (pure OOXML), and PDF (via LibreOffice)
from a structured Markdown conceptual English edition."""

import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SOFFICE = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def parse_inline_runs(text: str):
    """Parse **bold**, *italic*, and `code` into (text, bold, italic, code) tuples."""
    tokens = []
    pos = 0
    pattern = re.compile(r"(\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`)")
    for m in pattern.finditer(text):
        if m.start() > pos:
            tokens.append((text[pos : m.start()], False, False, False))
        if m.group(2) is not None:
            tokens.append((m.group(2), True, False, False))
        elif m.group(3) is not None:
            tokens.append((m.group(3), False, True, False))
        elif m.group(4) is not None:
            tokens.append((m.group(4), False, False, True))
        pos = m.end()
    if pos < len(text):
        tokens.append((text[pos:], False, False, False))
    return tokens or [(text, False, False, False)]


def xml_runs(text: str, base_color=None, base_size_hp=None, base_bold=False, base_italic=False, font="Georgia"):
    out = []
    for seg, b, it, code in parse_inline_runs(text):
        if not seg:
            continue
        rpr = []
        f = "Consolas" if code else font
        rpr.append(f'<w:rFonts w:ascii="{f}" w:hAnsi="{f}" w:cs="Arial"/>')
        if b or base_bold:
            rpr.append("<w:b/>")
        if it or base_italic:
            rpr.append("<w:i/>")
        if base_color:
            rpr.append(f'<w:color w:val="{base_color}"/>')
        if base_size_hp:
            rpr.append(f'<w:sz w:val="{base_size_hp}"/><w:szCs w:val="{base_size_hp}"/>')
        if code:
            rpr.append('<w:shd w:val="clear" w:color="auto" w:fill="F0F2F5"/>')
        out.append(f'<w:r><w:rPr>{"".join(rpr)}</w:rPr><w:t xml:space="preserve">{escape(seg)}</w:t></w:r>')
    return "".join(out)


def p_xml(runs_xml, ppr_inner=""):
    ppr = f"<w:pPr>{ppr_inner}</w:pPr>" if ppr_inner else ""
    return f"<w:p>{ppr}{runs_xml}</w:p>"


def build_table_xml(rows):
    if not rows:
        return ""
    ncols = max(len(r) for r in rows)
    col_w = int(9360 / max(ncols, 1))
    grid = "".join(f'<w:gridCol w:w="{col_w}"/>' for _ in range(ncols))
    tbl_pr = (
        "<w:tblPr>"
        '<w:tblW w:w="9360" w:type="dxa"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="1B4D3E"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="1B4D3E"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D0DBD6"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
        '<w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/>'
        '<w:left w:w="110" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar>'
        "</w:tblPr>"
    )
    tr_xmls = []
    for r_idx, row in enumerate(rows):
        padded = row + [""] * (ncols - len(row))
        is_hdr = r_idx == 0
        fill = "1B4D3E" if is_hdr else ("F4F8F6" if r_idx % 2 == 1 else "FFFFFF")
        tcs = []
        for cell in padded:
            tc_pr = f'<w:tcPr><w:tcW w:w="{col_w}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{fill}"/></w:tcPr>'
            runs = xml_runs(
                cell.strip(),
                base_color="FFFFFF" if is_hdr else "1F2933",
                base_size_hp=19 if is_hdr else 18,
                base_bold=is_hdr,
                font="Calibri",
            )
            tcs.append(f"<w:tc>{tc_pr}{p_xml(runs, '<w:spacing w:before=\"20\" w:after=\"20\" w:line=\"240\" w:lineRule=\"auto\"/>')}</w:tc>")
        tr_pr = "<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>" if is_hdr else "<w:trPr><w:cantSplit/></w:trPr>"
        tr_xmls.append(f"<w:tr>{tr_pr}{''.join(tcs)}</w:tr>")
    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(tr_xmls)}</w:tbl>" + p_xml("", '<w:spacing w:after="100"/>')


def markdown_to_body_xml(meta: dict, md_text: str) -> str:
    parts = []
    # --- COVER PAGE ---
    parts.append(p_xml(xml_runs(meta.get("series", "FIQH OF THE QUR'ANIC TONGUE  ·  ENGINEERING OF REVELATION"), base_color="1B4D3E", base_size_hp=20, base_bold=True, font="Calibri"), '<w:jc w:val="center"/><w:spacing w:before="1400" w:after="400"/>'))
    parts.append(p_xml("", '<w:pBdr><w:bottom w:val="single" w:sz="18" w:space="4" w:color="B8860B"/></w:pBdr><w:spacing w:after="400"/>'))
    parts.append(p_xml(xml_runs(meta["title_en"], base_color="102A43", base_size_hp=48, base_bold=True, font="Georgia"), '<w:jc w:val="center"/><w:spacing w:before="200" w:after="220" w:line="300" w:lineRule="auto"/>'))
    if meta.get("subtitle_en"):
        parts.append(p_xml(xml_runs(meta["subtitle_en"], base_color="334E68", base_size_hp=26, base_italic=True, font="Georgia"), '<w:jc w:val="center"/><w:spacing w:after="420" w:line="280" w:lineRule="auto"/>'))
    if meta.get("title_ar"):
        parts.append(p_xml(xml_runs(meta["title_ar"], base_color="1B4D3E", base_size_hp=24, base_bold=False, font="Arial"), '<w:bidi/><w:jc w:val="center"/><w:spacing w:after="500"/>'))
    parts.append(p_xml("", '<w:pBdr><w:bottom w:val="single" w:sz="12" w:space="4" w:color="1B4D3E"/></w:pBdr><w:spacing w:after="600"/>'))
    parts.append(p_xml(xml_runs("NASSER IBN DAWOOD", base_color="102A43", base_size_hp=28, base_bold=True, font="Calibri"), '<w:jc w:val="center"/><w:spacing w:after="140"/>'))
    parts.append(p_xml(xml_runs(f"Book {meta['book_number']}  ·  Medium Conceptual English Edition  ·  2026", base_color="486581", base_size_hp=21, font="Calibri"), '<w:jc w:val="center"/><w:spacing w:after="100"/>'))
    parts.append(p_xml(xml_runs("Open Access Digital Library (CC BY-SA 4.0)  ·  nasserhabitat.github.io/nasser-books-v2/", base_color="627D98", base_size_hp=19, font="Calibri"), '<w:jc w:val="center"/><w:spacing w:after="200"/>'))
    parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    # --- PARSE BODY MARKDOWN ---
    lines = md_text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        stripped = ln.strip()
        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if stripped in ("---", "***", "___"):
            parts.append(p_xml("", '<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="D0DBD6"/></w:pBdr><w:spacing w:before="100" w:after="160"/>'))
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and stripped.endswith("|"):
            tbl_rows = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                row_str = lines[i].strip().strip("|")
                cells = [c.strip() for c in row_str.split("|")]
                # Skip separator row (---)
                if not all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                    tbl_rows.append(cells)
                i += 1
            parts.append(build_table_xml(tbl_rows))
            continue

        # Blockquote (Qur'anic verses / callouts)
        if stripped.startswith(">"):
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            q_text = " ".join(q_lines)
            ppr = (
                '<w:pBdr><w:left w:val="single" w:sz="18" w:space="10" w:color="1B4D3E"/></w:pBdr>'
                '<w:shd w:val="clear" w:color="auto" w:fill="F4F8F6"/>'
                '<w:ind w:left="360" w:right="240"/>'
                '<w:spacing w:before="120" w:after="140" w:line="276" w:lineRule="auto"/>'
            )
            parts.append(p_xml(xml_runs(q_text, base_color="102A43", base_size_hp=21, base_italic=True, font="Georgia"), ppr))
            continue

        # Headings
        if stripped.startswith("# "):
            # Skip duplicate top title if identical to cover title
            text = stripped[2:].strip()
            ppr = '<w:pStyle w:val="Heading1"/><w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="4" w:color="1B4D3E"/></w:pBdr><w:spacing w:before="320" w:after="160"/>'
            parts.append(p_xml(xml_runs(text, base_color="1B4D3E", base_size_hp=32, base_bold=True, font="Georgia"), ppr))
            i += 1
            continue
        if stripped.startswith("## "):
            text = stripped[3:].strip()
            ppr = '<w:pStyle w:val="Heading1"/><w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="3" w:color="B8860B"/></w:pBdr><w:spacing w:before="280" w:after="140"/>'
            parts.append(p_xml(xml_runs(text, base_color="1B4D3E", base_size_hp=28, base_bold=True, font="Georgia"), ppr))
            i += 1
            continue
        if stripped.startswith("### "):
            text = stripped[4:].strip()
            ppr = '<w:pStyle w:val="Heading2"/><w:keepNext/><w:spacing w:before="200" w:after="100"/>'
            parts.append(p_xml(xml_runs(text, base_color="0F3460", base_size_hp=24, base_bold=True, font="Calibri"), ppr))
            i += 1
            continue
        if stripped.startswith("#### "):
            text = stripped[5:].strip()
            ppr = '<w:pStyle w:val="Heading3"/><w:keepNext/><w:spacing w:before="160" w:after="80"/>'
            parts.append(p_xml(xml_runs(text, base_color="334E68", base_size_hp=22, base_bold=True, font="Calibri"), ppr))
            i += 1
            continue

        # Bullet item
        if re.match(r"^[-*•▪]\s+", stripped):
            text = re.sub(r"^[-*•▪]\s+", "", stripped)
            ppr = '<w:ind w:left="420" w:hanging="220"/><w:spacing w:before="40" w:after="80" w:line="276" w:lineRule="auto"/>'
            bullet_run = '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="1B4D3E"/><w:b/><w:sz w:val="21"/></w:rPr><w:t xml:space="preserve">▪  </w:t></w:r>'
            parts.append(p_xml(bullet_run + xml_runs(text, base_color="1F2933", base_size_hp=21, font="Georgia"), ppr))
            i += 1
            continue

        # Numbered item
        m_num = re.match(r"^(\d+\.)\s+(.+)$", stripped)
        if m_num:
            num_tok, text = m_num.group(1), m_num.group(2)
            ppr = '<w:ind w:left="420" w:hanging="260"/><w:spacing w:before="40" w:after="80" w:line="276" w:lineRule="auto"/>'
            num_run = f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="1B4D3E"/><w:b/><w:sz w:val="21"/></w:rPr><w:t xml:space="preserve">{escape(num_tok)} </w:t></w:r>'
            parts.append(p_xml(num_run + xml_runs(text, base_color="1F2933", base_size_hp=21, font="Georgia"), ppr))
            i += 1
            continue

        # Normal paragraph
        ppr = '<w:jc w:val="both"/><w:spacing w:before="40" w:after="130" w:line="288" w:lineRule="auto"/>'
        parts.append(p_xml(xml_runs(stripped, base_color="1F2933", base_size_hp=21, font="Georgia"), ppr))
        i += 1

    return "\n".join(parts)


def write_docx(meta: dict, md_text: str, out_docx: Path):
    short_title = meta.get("short_title", meta["title_en"])[:70]
    body_xml = markdown_to_body_xml(meta, md_text)

    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
</Types>'''

    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''

    doc_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
</Relationships>'''

    styles_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W_NS}">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:rPr><w:rFonts w:ascii="Georgia" w:hAnsi="Georgia" w:cs="Arial"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:color w:val="1F2933"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="0"/></w:pPr>
    <w:rPr><w:b/><w:color w:val="1B4D3E"/><w:sz w:val="28"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="1"/></w:pPr>
    <w:rPr><w:b/><w:color w:val="0F3460"/><w:sz w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="2"/></w:pPr>
    <w:rPr><w:b/><w:color w:val="334E68"/><w:sz w:val="22"/></w:rPr>
  </w:style>
</w:styles>'''

    header_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:hdr xmlns:w="{W_NS}">
  <w:p>
    <w:pPr><w:jc w:val="right"/><w:pBdr><w:bottom w:val="single" w:sz="4" w:space="4" w:color="D9E2EC"/></w:pBdr></w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="627D98"/><w:sz w:val="17"/><w:i/></w:rPr><w:t>{escape(short_title)}  ·  Nasser Ibn Dawood</w:t></w:r>
  </w:p>
</w:hdr>'''

    footer_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="{W_NS}">
  <w:p>
    <w:pPr><w:jc w:val="center"/><w:pBdr><w:top w:val="single" w:sz="4" w:space="4" w:color="D9E2EC"/></w:pBdr></w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="627D98"/><w:sz w:val="17"/></w:rPr><w:t xml:space="preserve">Nasser Ibn Dawood Digital Library (CC BY-SA 4.0)   —   Page </w:t></w:r>
    <w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="1B4D3E"/><w:b/><w:sz w:val="17"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>
    <w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="1B4D3E"/><w:b/><w:sz w:val="17"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
    <w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:color w:val="1B4D3E"/><w:b/><w:sz w:val="17"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>
  </w:p>
</w:ftr>'''

    document_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}">
  <w:body>
    {body_xml}
    <w:sectPr>
      <w:headerReference w:type="default" r:id="rId2"/>
      <w:footerReference w:type="default" r:id="rId3"/>
      <w:titlePg/>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1300" w:right="1270" w:bottom="1300" w:left="1270" w:header="680" w:footer="680" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>'''

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/header1.xml", header_xml)
        zf.writestr("word/footer1.xml", footer_xml)
        zf.writestr("word/document.xml", document_xml)


def markdown_to_clean_txt(meta: dict, md_text: str) -> str:
    out = []
    out.append(meta.get("series", "FIQH OF THE QUR'ANIC TONGUE · ENGINEERING OF REVELATION"))
    out.append(meta["title_en"])
    if meta.get("subtitle_en"):
        out.append(meta["subtitle_en"])
    if meta.get("title_ar"):
        out.append(meta["title_ar"])
    out.append(f"Nasser Ibn Dawood  ·  Book {meta['book_number']}  ·  Medium Conceptual English Edition (2026)")
    out.append("Open Access Digital Library (CC BY-SA 4.0)  ·  https://nasserhabitat.github.io/nasser-books-v2/")
    out.append("")

    for ln in md_text.splitlines():
        s = ln.strip()
        if s in ("---", "***", "___"):
            continue
        # Remove table separator lines
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                continue
            s = " | ".join(cells)
        s = re.sub(r"^#{1,6}\s+", "", s)
        s = re.sub(r"^>\s*", "", s)
        s = re.sub(r"^[-*•]\s+", "• ", s)
        s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
        s = re.sub(r"\*(.+?)\*", r"\1", s)
        s = re.sub(r"`(.+?)`", r"\1", s)
        out.append(s)

    txt = "\n".join(out)
    txt = re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"
    return txt


def convert_docx_to_pdf(docx_path: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Use an isolated user profile so LibreOffice never collides with open instances
    prof = out_dir / ".lo_profile"
    prof.mkdir(parents=True, exist_ok=True)
    prof_uri = prof.resolve().as_uri()
    cmd = [
        str(SOFFICE),
        f"-env:UserInstallation={prof_uri}",
        "--headless",
        "--norestore",
        "--convert-to",
        "pdf",
        "--outdir",
        str(out_dir),
        str(docx_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(f"LibreOffice failed ({res.returncode}): {res.stdout}\n{res.stderr}")
    pdf_path = out_dir / (docx_path.stem + ".pdf")
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise RuntimeError(f"PDF not created at {pdf_path}: {res.stdout}\n{res.stderr}")
    return pdf_path


def build_one(meta_path: Path, md_path: Path, out_txt: Path, out_docx: Path, out_pdf_dir: Path):
    import json
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    md_text = md_path.read_text(encoding="utf-8")
    clean_txt = markdown_to_clean_txt(meta, md_text)
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    out_txt.write_text(clean_txt, encoding="utf-8", newline="\n")
    write_docx(meta, md_text, out_docx)
    pdf_path = convert_docx_to_pdf(out_docx, out_pdf_dir)
    words = len(clean_txt.split())
    print(f"BUILT Book {meta['book_number']} ({meta['id']}): {words:,} words | DOCX={out_docx.stat().st_size:,} B | PDF={pdf_path.stat().st_size:,} B")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print("Usage: build-conceptual-edition.py <meta.json> <source.md> <out.txt> <out.docx> <out_pdf_dir>")
        sys.exit(1)
    build_one(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]))
