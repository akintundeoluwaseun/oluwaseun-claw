"""Real Windows trial 22: a Word file is made into a PDF without LibreOffice."""

import pypdf
from docx import Document

from claw.tools import office_tools
from claw.tools.base import ToolError
from claw.tools.plain_pdf import write_plain_pdf


def _report(path):
    d = Document()
    d.add_heading("Weekly summary", 0)
    d.add_heading("Sales", 1)
    d.add_paragraph("Sales were steady at ₦250,000 (up 5%). " * 40)
    d.add_heading("Repairs", 1)
    d.add_paragraph("Twelve laptops were repaired.")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Fault", "Price"
    t.cell(1, 0).text, t.cell(1, 1).text = "Screen", "45000"
    d.save(path)


def test_plain_pdf_is_searchable(tmp_path):
    src = tmp_path / "Weekly summary.docx"
    _report(src)
    n = write_plain_pdf(src, tmp_path / "out.pdf")
    reader = pypdf.PdfReader(str(tmp_path / "out.pdf"))
    text = "".join(p.extract_text() for p in reader.pages)
    assert n == len(reader.pages) >= 1
    for word in ("Weekly summary", "Sales", "Repairs", "Twelve laptops", "Screen | 45000", "(up 5%)"):
        assert word in text, word


async def test_export_pdf_falls_back_without_libreoffice(tool_ctx, monkeypatch):
    folder = tool_ctx.settings.permissions.authorized_folders[0]
    from pathlib import Path
    src = Path(folder) / "Weekly summary.docx"
    _report(src)

    def no_office(_):
        raise ToolError("Saving as PDF needs LibreOffice (free), which is not installed.")
    monkeypatch.setattr(office_tools, "to_pdf", no_office)
    spec = tool_ctx and __import__("claw.tools.registry", fromlist=["build_registry"]).build_registry().get("export_pdf")
    r = await spec.handler(spec.parse_args({"path": str(src)}), tool_ctx)
    assert r.ok and r.verified and "plain PDF" in r.summary and r.data["path"].endswith(".pdf")
