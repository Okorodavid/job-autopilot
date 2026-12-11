"""Build an ATS-friendly CV (cv.docx + cv.pdf) from a job's spec.json.

Usage: python scripts/cv.py workspace/packs/<id>/spec.json

Titles, employers, dates, education and contact details always come from workspace/profile.yml by id,
so the tailoring step can reorder and reword bullets but cannot invent a job, a date or a qualification.
Layout is single column, real text, standard headings and no tables, images or text boxes, which ATS parsers read cleanly.
"""
import json
import os
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_json, load_profile  # noqa: E402

ACCENT = (0x1F, 0x3A, 0x5F)


def resolve(spec, p):
    """Merge the spec with the profile. Unknown role or project ids are an error, not a silent new job."""
    roles = {r["id"]: r for r in p.get("roles", []) or []}
    projects = {r["id"]: r for r in p.get("projects", []) or []}
    out_roles, out_projects = [], []
    for r in spec.get("roles", []):
        if r["id"] not in roles:
            raise SystemExit(f"spec role id '{r['id']}' is not in profile.yml")
        base = roles[r["id"]]
        out_roles.append(dict(title=base["title"], org=base["org"], dates=base.get("dates", ""), bullets=r.get("bullets") or base.get("bullets", [])))
    for r in spec.get("projects", []):
        if r["id"] not in projects:
            raise SystemExit(f"spec project id '{r['id']}' is not in profile.yml")
        base = projects[r["id"]]
        out_projects.append(dict(title=base["name"], org=base.get("desc", ""), dates=base.get("dates", ""), bullets=r.get("bullets") or base.get("bullets", [])))
    for key in ("certifications", "additional"):
        allowed = set(p.get(key, []) or [])
        bad = [x for x in spec.get(key, []) or [] if x not in allowed]
        if bad:
            raise SystemExit(f"spec {key} not in profile.yml (copy them exactly or add them to the profile once the person confirms): {bad}")
    c = p.get("contact", {}) or {}
    contact = "  |  ".join(x for x in (c.get("location"), c.get("phone"), c.get("email"), c.get("linkedin")) if x)
    return dict(
        name=p["name"], contact=contact, headline=spec.get("headline", ""), profile=spec["profile"],
        skills=spec.get("skills", []), roles=out_roles, projects=out_projects,
        additional=spec.get("additional", p.get("additional", []) or []),
        education=p.get("education", []) or [],
        certs=spec.get("certifications", p.get("certifications", []) or []),
    )


# ---------------------------------------------------------------- DOCX

def _para(doc, text="", bold=False, size=None, align=None, after=2, before=0, color=None, italic=False):
    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(after)
    para.paragraph_format.space_before = Pt(before)
    if align is not None:
        para.alignment = align
    run = para.add_run(text)
    run.bold, run.italic = bold, italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor(*color)
    return para


def _heading(doc, text):
    para = _para(doc, text.upper(), bold=True, size=11.5, before=8, after=3, color=ACCENT)
    ppr = para._p.get_or_add_pPr()
    border, bottom = OxmlElement("w:pBdr"), OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "1F3A5F")):
        bottom.set(qn(k), v)
    border.append(bottom)
    ppr.append(border)


def _entry(doc, title, org, dates):
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(5)
    para.paragraph_format.space_after = Pt(1)
    para.add_run(title).bold = True
    if org:
        para.add_run(f"  |  {org}")
    if dates:
        para.add_run(f"\t{dates}").italic = True
        para.paragraph_format.tab_stops.add_tab_stop(Cm(17.4), alignment=2)


def _bullet(doc, text):
    para = doc.add_paragraph(text, style="List Bullet")
    para.paragraph_format.space_after = Pt(1.5)


def build_docx(cv, path):
    doc = Document()
    for s in doc.sections:
        s.top_margin, s.bottom_margin, s.left_margin, s.right_margin = Cm(1.5), Cm(1.4), Cm(1.8), Cm(1.8)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    _para(doc, cv["name"], bold=True, size=17, align=WD_ALIGN_PARAGRAPH.CENTER, after=0, color=ACCENT)
    _para(doc, cv["contact"], size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    if cv["headline"]:
        _para(doc, cv["headline"], bold=True, size=11, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    _heading(doc, "Profile")
    _para(doc, cv["profile"])
    if cv["skills"]:
        _heading(doc, "Key Skills")
        _para(doc, "  |  ".join(cv["skills"]), size=10)
    _heading(doc, "Work Experience")
    for r in cv["roles"]:
        _entry(doc, r["title"], r["org"], r["dates"])
        for b in r["bullets"]:
            _bullet(doc, b)
    if cv["projects"]:
        _heading(doc, "Projects")
        for r in cv["projects"]:
            _entry(doc, r["title"], r["org"], r["dates"])
            for b in r["bullets"]:
                _bullet(doc, b)
    if cv["additional"]:
        _heading(doc, "Additional Experience")
        for a in cv["additional"]:
            _bullet(doc, a)
    _heading(doc, "Education")
    for e in cv["education"]:
        _entry(doc, e.get("qualification", ""), e.get("institution", ""), e.get("dates", ""))
    if cv["certs"]:
        _heading(doc, "Certifications")
        for c in cv["certs"]:
            _bullet(doc, c)
    doc.save(path)


# ---------------------------------------------------------------- PDF (no Word needed)

def build_pdf(cv, path, letter=False):
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    acc = colors.Color(*(c / 255 for c in ACCENT))
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=9.6, leading=12.2)
    name = ParagraphStyle("n", parent=base, fontName="Helvetica-Bold", fontSize=16, leading=19, alignment=TA_CENTER, textColor=acc)
    centre = ParagraphStyle("c", parent=base, fontSize=8.8, alignment=TA_CENTER)
    head_s = ParagraphStyle("hl", parent=base, fontName="Helvetica-Bold", fontSize=10.4, alignment=TA_CENTER, spaceBefore=2)
    sec = ParagraphStyle("s", parent=base, fontName="Helvetica-Bold", fontSize=10.6, textColor=acc, spaceBefore=7, spaceAfter=2)
    width = (LETTER if letter else A4)[0] - 3.6 * cm

    def section(title):
        t = Table([[Paragraph(title.upper(), sec)]], colWidths=[width])
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.6, acc), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
        return t

    def entry(title, org, dates):
        left = f"<b>{esc(title)}</b>" + (f"  |  {esc(org)}" if org else "")
        t = Table([[Paragraph(left, base), Paragraph(f"<i>{esc(dates)}</i>", ParagraphStyle("r", parent=base, alignment=2))]],
                  colWidths=[width * 0.74, width * 0.26])
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 1), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    def bullets(items):
        return ListFlowable([ListItem(Paragraph(esc(b), base), leftIndent=10) for b in items], bulletType="bullet",
                            start="•", leftIndent=10, bulletFontSize=8)

    s = [Paragraph(esc(cv["name"]), name), Paragraph(esc(cv["contact"]), centre)]
    if cv["headline"]:
        s.append(Paragraph(esc(cv["headline"]), head_s))
    s += [section("Profile"), Paragraph(esc(cv["profile"]), base)]
    if cv["skills"]:
        s += [section("Key Skills"), Paragraph(esc("  |  ".join(cv["skills"])), base)]
    s.append(section("Work Experience"))
    for r in cv["roles"]:
        s += [entry(r["title"], r["org"], r["dates"]), bullets(r["bullets"])]
    if cv["projects"]:
        s.append(section("Projects"))
        for r in cv["projects"]:
            s += [entry(r["title"], r["org"], r["dates"]), bullets(r["bullets"])]
    if cv["additional"]:
        s += [section("Additional Experience"), bullets(cv["additional"])]
    s.append(section("Education"))
    for e in cv["education"]:
        s.append(entry(e.get("qualification", ""), e.get("institution", ""), e.get("dates", "")))
    if cv["certs"]:
        s += [section("Certifications"), bullets(cv["certs"])]
    pages = []
    doc = SimpleDocTemplate(path, pagesize=LETTER if letter else A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.4 * cm, bottomMargin=1.3 * cm, title=f"{cv['name']} CV", author=cv["name"])
    doc.build(s + [Spacer(1, 1)], onLaterPages=lambda c, d: pages.append(1), onFirstPage=lambda c, d: pages.append(1))
    return len(pages)


def main(spec_path):
    spec = load_json(spec_path)
    p = load_profile()
    cv = resolve(spec, p)
    out = os.path.dirname(os.path.abspath(spec_path))
    build_docx(cv, os.path.join(out, "cv.docx"))
    letter = (p.get("targets", {}) or {}).get("country", "gb").lower() in ("us", "ca")
    pages = build_pdf(cv, os.path.join(out, "cv.pdf"), letter=letter)
    odd = sorted({ch for ch in json.dumps(cv, ensure_ascii=False) if ord(ch) > 255 and ch not in "\u2013\u2014\u2018\u2019\u201c\u201d\u2022\u20ac"})
    if odd:
        print(f"  note: the PDF font can't show {''.join(odd)} - upload cv.docx instead, or save it as PDF from Word")
    print(f"{out}: cv.docx + cv.pdf, {pages} page(s)" + ("  <- over 2 pages: cut bullets" if pages > 2 else ""))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for a in sys.argv[1:]:
        main(a)
