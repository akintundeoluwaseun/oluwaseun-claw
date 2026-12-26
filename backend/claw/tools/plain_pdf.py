"""A plain PDF from a Word file, for computers without LibreOffice or Word.

Real Windows trial 22: "Make a PDF of the Weekly summary report" failed - no LibreOffice - and the brain
then said the PDF was saved. Most budget laptops have neither office suite, so the words of a .docx
(headings, paragraphs, table rows) are written into a real, searchable PDF by this small writer. Layout,
pictures and fonts are not kept, and the result says so.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

PAGE_W, PAGE_H, MARGIN = 595, 842, 56          # A4 in points
SIZES = {"title": 20, "h1": 15, "h2": 13, "body": 11}


def _lines_of(docx: Path) -> list[tuple[str, str]]:
    from docx import Document  # noqa: PLC0415

    doc = Document(str(docx))
    out: list[tuple[str, str]] = []
    for p in doc.paragraphs:
        text = p.text.strip()
        style = (p.style.name or "").lower() if p.style is not None else ""
        kind = "title" if style == "title" else "h1" if style == "heading 1" else "h2" if style.startswith("heading") else "body"
        out.append((kind, text))
    for table in doc.tables:
        out.append(("body", ""))
        for row in table.rows:
            out.append(("body", " | ".join(c.text.strip() for c in row.cells)))
    return out


def _esc(s: str) -> str:
    s = s.encode("cp1252", "replace").decode("cp1252")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_plain_pdf(docx: Path, pdf: Path) -> int:
    """Write the PDF; returns the number of pages."""
    pages: list[list[str]] = [[]]
    y = PAGE_H - MARGIN
    for kind, text in _lines_of(docx):
        size = SIZES[kind]
        width = max(20, int((PAGE_W - 2 * MARGIN) / (size * 0.5)))
        wrapped = textwrap.wrap(text, width) or [""]
        if kind != "body":
            y -= size * 0.6
        for line in wrapped:
            if y - size * 1.4 < MARGIN:
                pages.append([])
                y = PAGE_H - MARGIN
            y -= size * 1.4
            font = "F2" if kind != "body" else "F1"
            pages[-1].append(f"BT /{font} {size} Tf {MARGIN} {y:.1f} Td ({_esc(line)}) Tj ET")
    objs: list[bytes] = []
    kids = []
    n_pages = len(pages)
    # 1 catalog, 2 pages, 3 font regular, 4 font bold, then (page, content) pairs
    for i, ops in enumerate(pages):
        kids.append(f"{5 + 2 * i} 0 R")
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {n_pages} >>".encode())
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    for i, ops in enumerate(pages):
        stream = "\n".join(ops).encode("cp1252", "replace")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6 + 2 * i} 0 R >>".encode())
        objs.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    body = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, obj in enumerate(objs, start=1):
        offsets.append(len(body))
        body += f"{n} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(body)
    body += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    body += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    body += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    pdf.write_bytes(bytes(body))
    return n_pages
