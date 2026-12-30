"""Turns a brief version into a PDF. Understands the small Markdown subset that briefs use."""

import logging
from pathlib import Path
import re

from fpdf import FPDF

from app.models.brief import BriefVersion

FONTS = Path(__file__).resolve().parents[1] / "data" / "fonts"
NAVY, TEAL, GREY = (11, 19, 43), (13, 148, 136), (90, 100, 120)
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_STATUS = {
    "draft": "Draft, not approved", "sent": "Waiting for approval", "approved": "Approved",
    "changes_requested": "Changes requested", "rejected": "Rejected",
}
_SOURCE = {
    "client_account": "signed in to their account", "client_link": "through the private client link",
    "recorded_by_freelancer": "recorded by the freelancer",
}
logging.getLogger("fontTools").setLevel(logging.ERROR)


class _BriefPdf(FPDF):
    def __init__(self, footer_text: str) -> None:
        super().__init__(format="A4")
        self.footer_text = footer_text
        for style, name in (("", "Regular"), ("B", "Bold")):
            self.add_font("Noto", style, FONTS / f"NotoSans-{name}.ttf")
            self.add_font("Deva", style, FONTS / f"NotoSansDevanagari-{name}.ttf")
        self.set_fallback_fonts(["Deva"], exact_match=False)
        self.set_text_shaping(True)  # joins Hindi letters correctly
        self.set_margins(20, 18, 20)
        self.set_auto_page_break(True, margin=20)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("Noto", size=8)
        self.set_text_color(*GREY)
        self.cell(0, 6, f"{self.footer_text}  ·  Page {self.page_no()}/{{nb}}", align="C")

    def rich(self, text: str, size: float = 10.5, height: float = 5.6, indent: float = 0, color=NAVY) -> None:
        """Write one paragraph with **bold** parts, wrapping at the indent."""
        self.set_left_margin(20 + indent)
        self.set_x(20 + indent)
        self.set_text_color(*color)
        for index, part in enumerate(_BOLD.split(text)):
            if part:
                self.set_font("Noto", "B" if index % 2 else "", size)
                self.write(height, part)
        self.ln(height)
        self.set_left_margin(20)

    def heading(self, text: str, level: int) -> None:
        size = {1: 19, 2: 13}.get(level, 11)
        if self.get_y() > self.h - 45:  # keep a heading with the text below it
            self.add_page()
        self.ln(0 if level == 1 else 3)
        self.rich(f"**{text.replace('**', '')}**", size, size * 0.5, color=NAVY if level == 1 else TEAL)
        self.ln(1.5)


def brief_pdf(brief: BriefVersion) -> bytes:
    """Render the brief, its status and who decided."""
    pdf = _BriefPdf(f"BriefReady  ·  Version {brief.version_number}  ·  {_STATUS.get(brief.status, brief.status)}")
    pdf.set_title(brief.title)
    pdf.add_page()
    lines = brief.content_markdown.splitlines()
    if not any(line.startswith("# ") for line in lines):
        pdf.heading(brief.title, 1)
    for raw in lines:
        line = raw.strip()
        if not line:
            pdf.ln(1.5)
        elif match := re.match(r"(#{1,6})\s+(.*)", line):
            pdf.heading(match[2], len(match[1]))
        elif line.startswith(("- ", "* ")):
            pdf.set_font("Noto", size=10.5)
            pdf.set_text_color(*TEAL)
            pdf.set_x(22)
            pdf.cell(4, 5.6, "•")
            pdf.rich(line[2:], indent=6)
        elif line.startswith(">"):
            pdf.rich(line.lstrip("> "), 9.5, 5.2, indent=8, color=GREY)
        else:
            pdf.rich(line)
    decisions = sorted(brief.approval_records, key=lambda a: a.id)
    if decisions:
        pdf.heading("Decisions", 2)
        for d in decisions:
            how = _SOURCE.get(d.source, d.source)
            verdict = _STATUS.get(d.decision, d.decision)
            pdf.rich(f"**{verdict}** by {d.approver_name} ({d.approver_role}) on {d.approved_at:%d %b %Y}, {how}.")
            if d.comments:
                pdf.rich(d.comments, 9.5, 5.2, indent=8, color=GREY)
    return bytes(pdf.output())
