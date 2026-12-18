from __future__ import annotations

from pathlib import Path
from io import BytesIO
from textwrap import wrap

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as PdfImage,
    PageBreak,
    Paragraph as PdfParagraph,
    SimpleDocTemplate,
    Spacer,
    Table as PdfTable,
    TableStyle,
)
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent
TEMPLATE = Path.home() / "Downloads" / "WILDALERT_Mini_Project_Report_Revised (1).docx"
OUTPUT = ROOT / "InternAlign_AI_Mini_Project_Report_Final.docx"
PDF_OUTPUT = ROOT / "InternAlign_AI_Mini_Project_Report_Final.pdf"
SCREENSHOTS = {
    name: ASSETS / "screenshots_color" / f"{name}.png"
    for name in (
        "dashboard", "profile", "resume", "search",
        "recommendations", "tracker", "analytics",
    )
}
NAVY = (0, 0, 0)
BLUE = (0, 0, 0)
PALE = (255, 255, 255)
INK = (0, 0, 0)
GREY = (80, 80, 80)
WHITE = (255, 255, 255)
FONT_FILE = Path(r"C:\Windows\Fonts\arial.ttf")
FONT_BOLD_FILE = Path(r"C:\Windows\Fonts\arialbd.ttf")


def font(size: int, bold: bool = False):
    source = FONT_BOLD_FILE if bold else FONT_FILE
    try:
        return ImageFont.truetype(str(source), size)
    except OSError:
        return ImageFont.load_default()


def draw_box(draw, box, text, fill=PALE, outline=BLUE, size=27):
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=outline, width=3)
    lines = []
    for paragraph in text.split("\n"):
        lines.extend(wrap(paragraph, width=max(13, int((x2 - x1) / (size * 0.62)))))
    line_height = size + 8
    y = (y1 + y2 - len(lines) * line_height) / 2
    for line in lines:
        bounds = draw.textbbox((0, 0), line, font=font(size, True))
        x = (x1 + x2 - (bounds[2] - bounds[0])) / 2
        draw.text((x, y), line, font=font(size, True), fill=INK)
        y += line_height


def arrow(draw, start, end, color=BLUE, width=5):
    draw.line((start, end), fill=color, width=width)
    import math

    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 18
    left = (
        end[0] - length * math.cos(angle - math.pi / 6),
        end[1] - length * math.sin(angle - math.pi / 6),
    )
    right = (
        end[0] - length * math.cos(angle + math.pi / 6),
        end[1] - length * math.sin(angle + math.pi / 6),
    )
    draw.polygon([end, left, right], fill=color)


def save_diagram(name, title, boxes, connections, size=(1800, 760)):
    image = Image.new("RGB", size, WHITE)
    draw = ImageDraw.Draw(image)
    draw.text((50, 26), title, font=font(36, True), fill=NAVY)
    for box, label in boxes:
        draw_box(draw, box, label)
    for start, end in connections:
        arrow(draw, start, end)
    path = ASSETS / name
    image.save(path, dpi=(240, 240))
    return path


def make_diagrams():
    save_diagram(
        "fig_3_1_architecture.png",
        "InternAlign AI: logical system architecture",
        [
            ((520, 90, 1280, 205), "Student / browser\nProfile, search and learning actions"),
            ((520, 260, 1280, 375), "Streamlit presentation layer\nWelcome, dashboard and 13 application pages"),
            ((95, 475, 500, 650), "Profile and resume\nPDF text + keyword skills"),
            ((545, 475, 950, 650), "Recommendation services\nSkill match, eligibility, ranking, ML"),
            ((995, 475, 1400, 650), "Career development\nSkill gap, simulator, roadmap, quiz"),
            ((1450, 475, 1730, 650), "Tracking and analytics\nGmail updates + charts"),
            ((120, 675, 560, 745), "Supabase Auth / profile / application records"),
            ((645, 675, 1120, 745), "Sample CSV + Adzuna + Jobicy (external feeds)"),
            ((1220, 675, 1690, 745), "PyMuPDF | scikit-learn | Ollama | Gmail API"),
        ],
        [
            ((900, 205), (900, 255)),
            ((650, 375), (300, 465)),
            ((780, 375), (750, 465)),
            ((1000, 375), (1200, 465)),
            ((1150, 375), (1580, 465)),
            ((300, 650), (330, 665)),
            ((750, 650), (850, 665)),
            ((1200, 650), (1400, 665)),
        ],
        (1800, 780),
    )
    save_diagram(
        "fig_3_2_workflow.png",
        "Student journey through the prototype",
        [
            ((70, 260, 330, 430), "1. Register / sign in"),
            ((370, 260, 630, 430), "2. Complete profile"),
            ((670, 260, 930, 430), "3. Load sample + live listings"),
            ((970, 260, 1230, 430), "4. Rank and inspect matches"),
            ((1270, 260, 1530, 430), "5. Review gaps / practice"),
            ((1570, 260, 1740, 430), "6. Track progress"),
        ],
        [
            ((330, 345), (360, 345)),
            ((630, 345), (660, 345)),
            ((930, 345), (960, 345)),
            ((1230, 345), (1260, 345)),
            ((1530, 345), (1560, 345)),
        ],
        (1800, 520),
    )
    save_diagram(
        "fig_3_3_dfd.png",
        "Context-level data flow",
        [
            ((75, 265, 400, 440), "Student\nProfile / search criteria"),
            ((700, 235, 1100, 470), "InternAlign AI\nParse, normalize,\nrank and display"),
            ((1400, 85, 1730, 245), "Internship providers\nAdzuna / Jobicy"),
            ((1400, 290, 1730, 450), "Supabase\nAuth, profiles,\napplication records"),
            ((1400, 500, 1730, 650), "Gmail API\nRead-only updates"),
            ((700, 545, 1100, 690), "Student outputs\nRankings, gaps,\npractice and analytics"),
        ],
        [
            ((400, 345), (690, 345)),
            ((1400, 165), (1110, 280)),
            ((1110, 345), (1390, 365)),
            ((1400, 575), (1110, 420)),
            ((900, 475), (900, 535)),
        ],
        (1800, 740),
    )
    save_diagram(
        "fig_3_4_recommendation.png",
        "Recommendation and eligibility process",
        [
            ((550, 80, 1250, 175), "Read student skills, interests, work mode and eligibility"),
            ((550, 220, 1250, 315), "Normalize skills and split listing skills"),
            ((550, 360, 1250, 455), "Compute skill overlap and preference scores"),
            ((550, 500, 1250, 595), "Check degree, year and experience eligibility"),
            ((550, 640, 1250, 735), "Sort eligible first, then descending weighted match"),
        ],
        [
            ((900, 175), (900, 215)),
            ((900, 315), (900, 355)),
            ((900, 455), (900, 495)),
            ((900, 595), (900, 635)),
        ],
        (1800, 800),
    )
    save_diagram(
        "fig_3_5_skill_gap.png",
        "Skill-gap analysis workflow",
        [
            ((80, 270, 430, 435), "Student profile\nCurrent skill set"),
            ((720, 270, 1080, 435), "Selected listing\nRequired skills"),
            ((1370, 100, 1720, 260), "Normalize and compare\nset intersection"),
            ((1370, 330, 1720, 490), "Matched skills\nand missing skills"),
            ((720, 540, 1080, 690), "Compatibility %\n+ skills to learn"),
        ],
        [
            ((430, 350), (710, 350)),
            ((1080, 350), (1360, 190)),
            ((1545, 260), (1545, 320)),
            ((1370, 410), (1090, 605)),
        ],
        (1800, 760),
    )
    save_diagram(
        "fig_3_6_whatif.png",
        "What-if skill readiness simulation",
        [
            ((70, 260, 390, 430), "Current profile skills"),
            ((465, 260, 785, 430), "Select extra skills"),
            ((860, 260, 1180, 430), "Create simulated skill set"),
            ((1255, 110, 1715, 270), "Calculate current match"),
            ((1255, 390, 1715, 550), "Calculate simulated match"),
            ((720, 565, 1130, 700), "Show difference\n(no profile overwrite)"),
        ],
        [
            ((390, 345), (455, 345)),
            ((785, 345), (850, 345)),
            ((1180, 345), (1245, 190)),
            ((1180, 345), (1245, 470)),
            ((1485, 270), (1485, 380)),
            ((1255, 470), (1140, 625)),
            ((1255, 190), (1140, 625)),
        ],
        (1800, 760),
    )
    return [
        ASSETS / "fig_3_1_architecture.png",
        ASSETS / "fig_3_2_workflow.png",
        ASSETS / "fig_3_3_dfd.png",
        ASSETS / "fig_3_4_recommendation.png",
        ASSETS / "fig_3_5_skill_gap.png",
        ASSETS / "fig_3_6_whatif.png",
    ]


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    tr_pr.append(repeat)


def prevent_row_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    element = OxmlElement("w:cantSplit")
    tr_pr.append(element)


def set_run_font(run, size=12, bold=None, color=None, italic=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_para(doc, text="", *, bold=False, italic=False, align=None,
             size=12, line=1.5, before=0, after=6, style=None):
    paragraph = doc.add_paragraph(style=style)
    if align is not None:
        paragraph.alignment = align
    elif style not in ("Title", "Heading 1", "Heading 2"):
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.keep_together = True
    if text:
        run = paragraph.add_run(text)
        if size >= 16:
            rendered_size = 16
        elif size >= 14:
            rendered_size = 14
        else:
            rendered_size = 12
        set_run_font(run, size=rendered_size, bold=bold, italic=italic)
    return paragraph


def add_heading(doc, text, level=1):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.keep_together = True
    paragraph.paragraph_format.space_before = Pt(7 if level == 1 else 5)
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.paragraph_format.line_spacing = 1.0
    if level == 1:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        size = 16
    else:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        size = 14
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=True, color=(0, 0, 0))
    return paragraph


def add_chapter(doc, number, name):
    add_heading(doc, f"CHAPTER {number}: {name.upper()}", 1)


def add_bullets(doc, items, size=11.5):
    for item in items:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.first_line_indent = Inches(-0.15)
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.keep_together = True
        run = paragraph.add_run(f"\u2022 {item}")
        set_run_font(run, size=12)


def style_report_table(table):
    table.style = "Normal Table"
    table_properties = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4")
        border.set(qn("w:color"), "000000")
        borders.append(border)
    table_properties.append(borders)


def add_table(doc, headers, rows, widths=None, font_size=9.5):
    font_size = 12
    table = doc.add_table(rows=1, cols=len(headers))
    style_report_table(table)
    table.autofit = False
    if widths:
        for col, width in zip(table.columns, widths):
            col.width = Inches(width)
    header = table.rows[0]
    set_repeat_table_header(header)
    prevent_row_split(header)
    for idx, value in enumerate(headers):
        cell = header.cells[idx]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.space_before = Pt(2)
        paragraph.paragraph_format.line_spacing = 1.5
        run = paragraph.add_run(str(value))
        set_run_font(run, font_size, True, INK)
    for row_data in rows:
        row = table.add_row()
        prevent_row_split(row)
        for idx, value in enumerate(row_data):
            cell = row.cells[idx]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            paragraph.paragraph_format.space_after = Pt(1)
            paragraph.paragraph_format.space_before = Pt(1)
            paragraph.paragraph_format.line_spacing = 1.5
            run = paragraph.add_run(str(value))
            set_run_font(run, font_size, color=INK)
    add_para(doc, "", line=1.0, after=2)
    return table


def add_caption(doc, text):
    add_para(
        doc, text, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER,
        size=12, line=1.0, before=2, after=5,
    )


def add_figure(doc, path, caption, width=6.1):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.keep_together = True
    paragraph.add_run().add_picture(str(path), width=Inches(width))
    add_caption(doc, caption)


def add_side_by_side_figures(doc, figures):
    table = doc.add_table(rows=1, cols=len(figures))
    table.style = "Normal Table"
    table.autofit = False
    for cell, (path, caption) in zip(table.rows[0].cells, figures):
        cell.width = Inches(3.1)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.add_run().add_picture(str(path), width=Inches(2.95))
        caption_paragraph = cell.add_paragraph()
        caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption_paragraph.paragraph_format.line_spacing = 1.5
        caption_paragraph.paragraph_format.space_after = Pt(3)
        set_run_font(caption_paragraph.add_run(caption), size=12, italic=True)


def add_placeholder(doc, label, caption, height=1.1):
    table = doc.add_table(rows=1, cols=1)
    style_report_table(table)
    table.rows[0].height = Inches(height)
    cell = table.cell(0, 0)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.line_spacing = 1.5
    run = paragraph.add_run(
        "SCREENSHOT PLACEHOLDER - AUTHENTIC CAPTURE NOT PROVIDED\n"
        + label
    )
    set_run_font(run, 12, True, INK)
    add_caption(doc, caption)


def page_break(doc):
    doc.add_page_break()


def add_page_field(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run("InternAlign AI | Page ")
    set_run_font(run, 12)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def configure_doc(doc):
    section = doc.sections[0]
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(12)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    header = section.header.paragraphs[0]
    header.clear()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    header.paragraph_format.space_after = Pt(0)
    set_run_font(
        header.add_run("NEW HORIZON COLLEGE OF ENGINEERING | InternAlign AI"),
        size=12,
    )
    footer = section.footer.paragraphs[0]
    footer.clear()
    add_page_field(footer)


def new_report_document():
    if not TEMPLATE.is_file():
        raise FileNotFoundError(f"Report template not found: {TEMPLATE}")
    doc = Document(TEMPLATE)
    body = doc._element.body
    children = list(body)
    cover_image_index = next(
        (
            index for index, child in enumerate(children)
            if child.tag == qn("w:p") and child.xpath(".//w:drawing")
        ),
        None,
    )
    for index, child in enumerate(children):
        if child.tag != qn("w:sectPr") and index != cover_image_index:
            body.remove(child)
    if cover_image_index is not None:
        cover_paragraph = next(
            child for child in body
            if child.tag == qn("w:p") and child.xpath(".//w:drawing")
        )
        for blip in cover_paragraph.xpath(".//a:blip"):
            rel_id = blip.get(qn("r:embed"))
            if not rel_id:
                continue
            image_part = doc.part.related_parts[rel_id]
            image_format = "PNG" if image_part.content_type.endswith("png") else "JPEG"
            with Image.open(BytesIO(image_part.blob)) as cover_image:
                grayscale_image = cover_image.convert("L").convert("RGB")
                output = BytesIO()
                grayscale_image.save(output, format=image_format)
            image_part._blob = output.getvalue()
    return doc


def add_cover(doc):
    add_para(doc, "UNIVERSITY / INSTITUTION NAME",
             bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=16, line=1.0, after=4)
    add_para(doc, "City, Country", align=WD_ALIGN_PARAGRAPH.CENTER,
             size=12, line=1.0, after=10)
    add_para(doc, "DEPARTMENT NAME",
             bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, line=1.0, after=6)
    add_para(doc, "Academic Year 2026-2027 (ODD)",
             align=WD_ALIGN_PARAGRAPH.CENTER, size=12, line=1.0, after=32)
    add_para(doc, "REPORT FOR", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             size=14, line=1.0, after=5)
    add_para(doc, "SOCIETAL BASED MINI PROJECT (24AIM57)",
             bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, line=1.0, after=5)
    add_para(doc, "ON", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             size=12, line=1.0, after=10)
    add_para(doc, "“InternAlign AI - Personalized and Adaptive\nInternship Recommendation System”",
             bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=18, line=1.2, after=20)
    add_para(doc, "Submitted by", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             size=13, line=1.0, after=6)
    add_table(
        doc, ["Student Name", "University Seat Number"],
        [
            ["Student A", "Student ID A"],
            ["Student B", "Student ID B"],
        ],
        widths=[3.1, 3.1], font_size=12,
    )
    add_para(doc, "Under the Guidance of", bold=True,
             align=WD_ALIGN_PARAGRAPH.CENTER, size=13, line=1.0, before=18, after=5)
    add_para(doc, "Project Supervisor", bold=True,
             align=WD_ALIGN_PARAGRAPH.CENTER, size=13, line=1.0, after=2)
    add_para(doc, "Faculty Member, Department Name",
             align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, line=1.0, after=2)
    add_para(doc, "University / Institution Name",
             align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, line=1.0, after=0)


def add_certificate(doc):
    add_heading(doc, "DEPARTMENT OF ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING", 1)
    add_heading(doc, "CERTIFICATE", 1)
    add_para(
        doc,
        "Certified that the Societal Based Mini Project bearing subject code "
        "24AIM57 entitled “InternAlign AI - Personalized and Adaptive Internship "
        "Recommendation System” has been carried out by Student A (Student ID A) "
        "and Student B (Student ID B), students of Department Name at "
        "University / Institution Name, during the academic year 2026-2027 (ODD), "
        "under the guidance of the Project Supervisor.",
    )
    add_para(
        doc,
        "It is certified that the corrections and suggestions indicated during "
        "the internal assessment have been incorporated in this report. The "
        "project report is approved as it satisfies the academic requirements "
        "prescribed for the Societal Based Mini Project.",
    )
    add_para(
        doc,
        "The work described in this report is based on the project source "
        "available at the time of preparation. Results are reported only where "
        "supported by the implementation or test evidence.",
        italic=True, size=11,
    )
    add_para(doc, "\n\n", line=1.0, after=12)
    add_table(
        doc,
        ["Internal Guide", "Head of Department"],
        [
            ["Project Supervisor\nFaculty Member",
             "Department Head"],
            ["Signature: __________________\nDate: ______________",
             "Signature: __________________\nDate: ______________"],
        ],
        widths=[3.1, 3.1], font_size=12,
    )
    add_para(doc, "\nEXTERNAL VIVA EXAMINER", bold=True,
             align=WD_ALIGN_PARAGRAPH.CENTER, size=12, line=1.0, before=16, after=10)
    add_table(
        doc,
        ["Examiner", "Signature with date"],
        [
            ["1. ______________________________", "______________________________"],
            ["2. ______________________________", "______________________________"],
        ],
        widths=[3.1, 3.1], font_size=12,
    )


def add_acknowledgement(doc):
    add_heading(doc, "ACKNOWLEDGEMENT", 1)
    paragraphs = [
        "The successful completion of this Societal Based Mini Project has been "
        "made possible through the support, guidance and encouragement of many "
        "people. We express our sincere gratitude to everyone who contributed "
        "to the project and its academic review.",
        "We are grateful to the institution's leadership for providing the "
        "infrastructure and learning environment "
        "that enabled us to undertake this work.",
        "We express our gratitude to the institution's academic leadership for "
        "their encouragement and support, and for fostering an environment "
        "conducive to project-based learning.",
        "We extend our sincere thanks to the Department Head for guidance and "
        "for monitoring the mini-project review process. The feedback and review "
        "milestones helped us keep the work focused.",
        "We are especially thankful to the Project Supervisor for constructive "
        "suggestions, technical guidance and encouragement "
        "throughout the development and documentation of InternAlign AI.",
        "We thank the faculty members and technical staff of the department for "
        "their assistance, and our classmates, friends and families for their "
        "encouragement. Finally, we acknowledge the open-source communities and "
        "documentation authors whose tools and technical references supported "
        "the implementation.",
    ]
    for text in paragraphs:
        add_para(doc, text)
    add_para(doc, "Student A   |   Student B",
             bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, size=11, before=8)


def add_abstract(doc):
    add_heading(doc, "ABSTRACT", 1)
    text = (
        "Students seeking internships often encounter opportunities scattered "
        "across multiple websites, inconsistent role descriptions and limited "
        "guidance on whether their current skills satisfy a listing. This "
        "Societal Based Mini Project presents InternAlign AI, a web prototype "
        "that combines student-profile management, internship discovery and "
        "transparent skill-based matching. The application is implemented in "
        "Python using Streamlit, Pandas and Plotly. It loads a local demonstration "
        "CSV and can combine it with listings retrieved from Adzuna and Jobicy; "
        "source failures are surfaced while available sample listings remain "
        "visible. The recommendation engine normalizes selected skill synonyms, "
        "calculates required-skill overlap, applies domain and work-mode "
        "preferences, checks degree, study-year and experience eligibility, and "
        "ranks eligible listings before other results. A scikit-learn logistic "
        "regression model supplies an additional suitability indicator from a "
        "small illustrative dataset; its probability is not a real hiring "
        "probability. The prototype also provides PDF resume text extraction "
        "and keyword skill detection, a what-if skill simulator, a career "
        "readiness summary, project suggestions, a learning roadmap, AI-generated "
        "interview quizzes, and Gmail application-update tracking backed by "
        "Supabase records. The project addresses information fragmentation and "
        "skill-awareness barriers by presenting opportunities and learning "
        "actions in one interface. It is a decision-support prototype: live "
        "vacancies, employer legitimacy and recommendation quality require "
        "independent verification and broader evaluation."
    )
    add_para(doc, text)
    word_count = len(text.split())
    if not 200 <= word_count <= 250:
        raise ValueError(f"Abstract must be 200-250 words, got {word_count}")
    doc._abstract_word_count = word_count
    add_para(doc, f"Keywords: internship recommendation, skill matching, "
             f"career readiness, explainable ranking, student employability.",
             bold=True, size=11, before=6)


def add_contents(doc):
    add_heading(doc, "TABLE OF CONTENTS", 1)
    rows = [
        ("Certificate", "2"),
        ("Acknowledgement", "3"),
        ("Abstract", "4"),
        ("List of Tables and List of Figures", "6"),
        ("CHAPTER 1  INTRODUCTION", "7"),
        ("1.1 Introduction; 1.2 Objectives", "7"),
        ("1.3 Literature Survey", "8"),
        ("1.4 Existing System; 1.5 Proposed System", "9-10"),
        ("1.6 Societal Context; 1.7 Scope and Constraints", "11-12"),
        ("CHAPTER 2  SYSTEM REQUIREMENTS", "13"),
        ("2.1 Hardware; 2.2 Software; 2.3 Functional and Quality", "13-15"),
        ("CHAPTER 3  SYSTEM DESIGN", "16"),
        ("3.1 Architecture, Workflow and Data Flow", "16-17"),
        ("3.2 Recommendation, Skill Gap and What-If Algorithms", "18-19"),
        ("CHAPTER 4  IMPLEMENTATION", "20"),
        ("4.1 Pseudocode; 4.2 Implementation Details", "20-25"),
        ("CHAPTER 5  RESULTS AND DISCUSSIONS", "26"),
        ("5.1 Welcome; 5.2 Dashboard; 5.3 Student Profile", "26"),
        ("5.4 Resume; 5.5 Search; 5.6 Recommendations; 5.7 Skill Gap", "27-28"),
        ("5.8 What-If; 5.9 Roadmap; 5.10 Tracker and Analytics", "29"),
        ("CHAPTER 6  CONCLUSION AND FUTURE ENHANCEMENT", "30"),
        ("6.1 Conclusion; 6.2 Potential Improvements", "30-31"),
        ("REFERENCES", "32"),
    ]
    add_table(doc, ["Section", "Page"], rows, widths=[5.55, 0.7], font_size=12)


def add_lists(doc):
    add_heading(doc, "LIST OF TABLES AND LIST OF FIGURES", 1)
    tables = [
        ("1.1", "Existing and proposed internship-search capabilities", "10"),
        ("1.2", "Societal concerns and project safeguards", "11"),
        ("1.3", "Project scope and constraints", "12"),
        ("2.1", "Hardware requirements (recommended baseline)", "13"),
        ("2.2", "Software stack verified from project manifests", "14"),
        ("2.3", "Functional and quality requirements", "15"),
        ("3.1", "System component and responsibility mapping", "16"),
        ("3.2", "Recommendation score and eligibility rules", "18"),
        ("4.1", "Core pseudocode for ranking and skill comparison", "20"),
        ("4.2", "Implementation modules, inputs and outputs", "25"),
        ("5.1", "Functional evidence and validation limits", "29"),
    ]
    figures = [
        ("3.1", "Logical system architecture", "16"),
        ("3.2", "Student journey workflow", "17"),
        ("3.3", "Context-level data flow", "17"),
        ("3.4", "Recommendation and eligibility process", "18"),
        ("3.5", "Skill-gap analysis workflow", "19"),
        ("3.6", "What-if skill readiness simulation", "19"),
        ("5.1", "Welcome page and dashboard view", "26"),
        ("5.2", "Student profile (personal details masked)", "26"),
        ("5.3", "Resume analyzer", "27"),
        ("5.4", "Internship search", "27"),
        ("5.5", "AI internship recommendations", "28"),
        ("5.6", "Application tracker (account data masked)", "29"),
        ("5.7", "Analytics dashboard", "29"),
    ]
    rows = []
    for index in range(max(len(tables), len(figures))):
        table_row = tables[index] if index < len(tables) else ("", "", "")
        figure_row = figures[index] if index < len(figures) else ("", "", "")
        rows.append((*table_row, *figure_row))
    add_table(
        doc,
        ["Table No.", "Title", "Page", "Fig. No.", "Title", "Page"],
        rows,
        widths=[0.55, 2.2, 0.35, 0.55, 2.2, 0.35],
        font_size=12,
    )


def add_intro(doc):
    add_chapter(doc, 1, "Introduction")
    add_heading(doc, "1.1 Introduction", 2)
    add_para(
        doc,
        "Internships give engineering students an opportunity to apply "
        "classroom knowledge, build professional practice and explore career "
        "domains. In practice, discovery is fragmented: students search across "
        "job boards and company pages, while role descriptions use inconsistent "
        "skill names, eligibility criteria and work-mode labels. A student may "
        "find many postings but still lack a clear explanation of which role "
        "fits their present skills or what to learn next.",
    )
    add_para(
        doc,
        "InternAlign AI is a Python web application that brings profile "
        "management, internship listings, skill comparison and preparation "
        "features into a single Streamlit interface. A rule-based, transparent "
        "ranking step compares a student's entered skills and preferences with "
        "listing attributes. It reports matched and missing skills and separates "
        "eligibility checks from match scoring. A small logistic regression "
        "model is also used as an illustrative suitability signal, not as a "
        "hiring decision or validated employment forecast.",
    )
    add_heading(doc, "1.2 Objectives", 2)
    add_bullets(doc, [
        "Provide a central student-facing interface for profile, internship discovery and career preparation.",
        "Combine sample listings with optional external Adzuna and Jobicy results while reporting provider failures.",
        "Rank roles using explicit skill, domain and work-mode criteria and display eligibility reasons.",
        "Show skill overlap and missing skills so a student can plan targeted learning.",
        "Offer resume keyword extraction, what-if simulation, simple project suggestions and a staged learning roadmap.",
        "Support interview practice and Gmail-based application-update tracking, while communicating privacy and verification limits.",
        "Treat employability support as decision assistance: preserve student choice and do not claim guaranteed placement.",
    ])


def literature_page(doc, entries, synthesis=False):
    add_chapter(doc, 1, "Introduction")
    add_heading(doc, "1.3 Literature Survey", 2)
    for number, title, method, limitation in entries:
        add_para(doc, f"[{number}] {title}", bold=True, size=11.5, line=1.15, after=2)
        add_para(doc, f"Methodology and contribution: {method}",
                 size=11.2, line=1.23, after=3)
        add_para(doc, f"Limitation and relevance: {limitation}",
                 size=11.2, line=1.23, after=8)
    if synthesis:
        add_para(
            doc,
            "Synthesis and research gap. The reviewed literature establishes "
            "that personalization can use content, context and hybrid signals; "
            "that evaluation must match the recommendation task; and that "
            "diversity and understandable reasons matter beyond raw accuracy. "
            "However, broad recommender surveys do not by themselves solve the "
            "student's practical workflow of finding an internship, checking "
            "eligibility, understanding a skill gap and selecting a learning "
            "action. InternAlign AI addresses this integration gap with an "
            "interpretable prototype. Its current rule weights and keyword "
            "extraction are intentionally simple, and the available data do not "
            "support claims of fairness, real-world accuracy or placement uplift.",
            size=11.2, line=1.23, after=3,
        )


def add_existing(doc):
    add_heading(doc, "1.4 Existing System", 2)
    add_para(
        doc,
        "The current student workflow typically relies on general job portals, "
        "employer career pages, social networks, spreadsheets and email. These "
        "tools can expose many openings, but the student must manually decide "
        "whether each opportunity accepts their degree and year, whether the "
        "role is remote or local, how their skills compare with the description, "
        "and whether a listing is still valid. Repeating this process across "
        "sources creates high search effort and makes it easy to overlook a "
        "suitable role.",
    )
    add_para(
        doc,
        "Keyword searches also have a vocabulary problem: a profile may say "
        "“ML” while a listing says “machine learning,” or a role may require a "
        "combination of Python, data analysis and SQL. General portals commonly "
        "prioritize search relevance or broad popularity; that is not identical "
        "to personalized readiness for an undergraduate internship. The "
        "literature on recommendation warns that accuracy, diversity, context "
        "and explanations are different objectives [1], [4], [6], [9].",
    )
    add_para(
        doc,
        "Email-based application records are likewise disconnected from the "
        "search workflow. A student can miss application confirmations or "
        "interview notices, while manual tracking is prone to inconsistent "
        "status labels. Finally, a listing displayed online is not proof of "
        "employer legitimacy, current availability or fair conditions. These "
        "limitations motivate a unified decision-support tool, but they also "
        "require clear warnings: aggregation cannot replace independent "
        "verification or institutional placement services.",
    )
    add_heading(doc, "Observed gaps addressed", 2)
    add_bullets(doc, [
        "Fragmented search: present sample and optional provider listings in a single view.",
        "Opaque suitability: show a weighted match breakdown and explicit eligibility flags.",
        "No learning bridge: identify missing skills and show a simple learning route.",
        "Weak progress tracking: display application updates and aggregate dashboard counts.",
        "Trust risk: current source tags help identify feed origin but do not verify employers; verification remains a gap.",
    ])


def add_proposed(doc):
    add_heading(doc, "1.5 Proposed System", 2)
    add_para(
        doc,
        "InternAlign AI proposes a student-centred workflow in which profile "
        "attributes and skills inform search, ranking and preparation. The "
        "application loads the local internship CSV, optionally requests "
        "Adzuna results when credentials are configured, and requests Jobicy "
        "internship listings. It standardizes fields into a common record "
        "shape, labels each record by source, and removes duplicates using "
        "normalized role, company and location values. Provider failures are "
        "reported without discarding other available results.",
    )
    add_table(
        doc,
        ["Capability", "Current implementation", "User-facing value"],
        [
            ["Search", "Text, domain, work-mode and minimum-stipend filters",
             "Reduces manual browsing."],
            ["Recommendation", "80% skill, 10% domain, 10% work-mode score",
             "Shows a transparent comparison."],
            ["Eligibility", "Degree, year and experience checks",
             "Surfaces unmet requirements."],
            ["Readiness", "Missing-skill list and what-if comparison",
             "Connects job fit to learning."],
            ["Persistence", "Supabase profiles and application records",
             "Keeps account-linked information."],
        ],
        widths=[1.15, 3.05, 2.0], font_size=9.2,
    )
    add_para(
        doc,
        "The prototype combines deterministic rules with an additional "
        "LogisticRegression classifier trained from the supplied small "
        "illustrative CSV. Results remain reviewable: recommendation reasons "
        "name matched skills, and the system presents source and eligibility "
        "details. Features such as profile management, Gmail tracking and "
        "AI-generated interview questions depend on configured Supabase, Google "
        "OAuth or local Ollama services. An employer-trust analyzer is not "
        "present in the inspected source and is treated as future work.",
        size=11.5,
    )


def add_literature_survey(doc):
    add_heading(doc, "1.3 Literature Survey", 2)
    entries = [
        "[1] Adomavicius and Tuzhilin survey content-based, collaborative, "
        "hybrid and context-aware recommenders. Their taxonomy informs signal "
        "selection, but is not internship-specific or validation for fixed weights.",
        "[2] Burke compares hybrid recommender strategies and experiments. "
        "Combining methods can address individual weaknesses, but adds complexity "
        "and does not establish an internship-ranking optimum.",
        "[3] Schafer, Konstan and Riedl examine e-commerce recommendation "
        "applications. Their work supports connecting rankings to user actions, "
        "but consumer commerce does not establish employability benefits.",
        "[4] Herlocker, Konstan, Terveen and Riedl survey collaborative-filter "
        "evaluation. They show metrics must match the task; rating prediction "
        "does not establish internship usefulness, fairness or outcomes.",
        "[5] Koren, Bell and Volinsky describe latent-factor matrix "
        "factorization. It models user-item interactions, but needs interaction "
        "history and faces cold-start and explanation limits absent from this prototype.",
        "[6] Gunawardana and Shani classify recommendation metrics by task. "
        "Their survey cautions against proxy accuracy; a score alone cannot "
        "establish fairness or student benefit.",
        "[7] Bobadilla and colleagues survey recommendation families and open "
        "problems. The taxonomy gives context, but supplies no early-career "
        "benchmark or parameter setting for InternAlign AI.",
        "[8] Tarus, Niu and Mustafa review ontology-based e-learning "
        "recommendation. Structured learner and content knowledge motivates "
        "future course links, while ontology cost and domain transfer limit direct use.",
        "[9] Kunaver and Požrl survey diversity methods. Their work motivates "
        "coverage beyond near-duplicate rankings, but diversity can trade off "
        "against immediate relevance and is not optimized here.",
        "[10] Zhang and Chen survey explainable recommendation. Their "
        "perspectives motivate transparent skill-match reasons; explanation "
        "quality requires user evaluation and is not validated by simple messages.",
    ]
    table = doc.add_table(rows=0, cols=1)
    style_report_table(table)
    for entry in entries:
        cell = table.add_row().cells[0]
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.space_after = Pt(3)
        set_run_font(paragraph.add_run(entry), size=12, color=INK)


def add_societal_context(doc):
    add_heading(doc, "1.6 Societal Context and Relevance", 2)
    add_para(
        doc,
        "Internships can help students connect academic study with workplace "
        "practice, but opportunity discovery often depends on time, networks, "
        "digital access and familiarity with recruitment terminology. A single "
        "view of openings and required skills can reduce repeated searching "
        "and make role expectations easier to inspect, particularly for students "
        "without established professional networks.",
    )
    add_para(
        doc,
        "InternAlign AI is intended as decision support rather than a gatekeeper. "
        "It leaves the application decision with the student, exposes the "
        "listing source and separates a rule-based fit score from eligibility. "
        "This distinction matters because a score is not a measure of a "
        "student's ability or potential.",
    )
    add_table(
        doc, ["Societal concern", "Project contribution", "Safeguard"],
        [
            ["Fragmented access", "Unifies sample and optional provider listings.",
             "Retain source links and freshness caveats."],
            ["Unclear skill expectations", "Shows matched and missing skill terms.",
             "Describe overlap, not proficiency."],
            ["Unequal prior guidance", "Provides a basic roadmap and interview practice.",
             "Do not replace human career support."],
            ["Personal information", "Stores account-linked profile and tracker data.",
             "Use consent, least privilege and careful retention."],
        ],
        widths=[1.55, 2.45, 2.2], font_size=12,
    )


def add_scope_constraints(doc):
    add_heading(doc, "1.7 Scope, Assumptions and Constraints", 2)
    add_para(
        doc,
        "The prototype covers student profiles, internship search and source "
        "normalization, rule-based recommendations, eligibility checks, "
        "resume keyword extraction, skill-gap comparison, a what-if scenario, "
        "preparation features and application-update tracking. Its scope is "
        "the student-facing workflow; it does not automate employer decisions "
        "or submit applications on a student's behalf.",
    )
    add_table(
        doc, ["Area", "Included in current scope", "Constraint"],
        [
            ["Listings", "Sample CSV plus optional Adzuna and Jobicy feeds.",
             "Availability and legitimacy need external checking."],
            ["Recommendation", "Skill overlap, domain/work-mode preferences and eligibility.",
             "Weights are fixed and not outcome-validated."],
            ["Machine learning", "Separate logistic-regression suitability signal.",
             "Illustrative data; not a hiring probability."],
            ["Career support", "Static roadmap, project suggestions and quizzes.",
             "No measured learning outcomes."],
            ["Trust", "Source labels and original links.",
             "No employer-trust classifier is implemented."],
        ],
        widths=[1.15, 2.55, 2.5], font_size=12,
    )
    add_para(
        doc,
        "Operation assumes valid configuration for cloud-dependent features, "
        "network access for external providers, readable text in uploaded PDFs "
        "and student review of extracted or synchronized information. These "
        "assumptions limit the prototype and guide the future work described "
        "in Chapter 6.",
    )


def add_requirements_hardware(doc):
    add_chapter(doc, 2, "System Requirements")
    add_heading(doc, "2.1 Hardware Requirements", 2)
    add_para(
        doc,
        "The repository does not specify a measured minimum hardware profile. "
        "The following is a practical development and demonstration baseline "
        "for a local Streamlit process, data libraries and a browser; it is a "
        "recommendation, not a benchmark or deployment guarantee. Performance "
        "depends on browser load, dataset size and whether optional local AI "
        "services are enabled.",
    )
    add_table(
        doc, ["Component", "Recommended baseline", "Rationale"],
        [
            ["CPU", "64-bit, 4 logical cores or higher",
             "Supports Python, browser and data processing."],
            ["Memory", "8 GB minimum; 16 GB preferred",
             "Leaves room for browser, Streamlit and ML libraries."],
            ["Storage", "2 GB free for environment and project files",
             "Excludes optional local Ollama model storage."],
            ["Display", "1366 x 768 or higher",
             "Comfortable Streamlit dashboard viewing."],
            ["Network", "Stable Internet for APIs, Supabase and Gmail",
             "Live sources and cloud features need connectivity."],
        ],
        widths=[1.0, 2.2, 3.0], font_size=9,
    )
    add_para(
        doc,
        "A general-purpose 64-bit laptop is sufficient for the rule-based "
        "demonstration and small CSV data. Running a local Ollama model can "
        "require additional memory and storage; the report does not claim a "
        "measured minimum for model inference.",
    )


def add_requirements_software(doc):
    add_heading(doc, "2.2 Software Requirements", 2)
    add_table(
        doc, ["Technology", "Use evidenced in source"],
        [
            ["Python / Streamlit", "Application logic and interactive multipage UI."],
            ["Pandas / Plotly", "Listing tables, normalization and charts."],
            ["scikit-learn", "LogisticRegression, train/test split and classification metrics."],
            ["PyMuPDF (fitz)", "Text extraction from uploaded PDF resumes."],
            ["Supabase Python client", "Authentication and profile/application persistence."],
            ["Requests, Adzuna and Jobicy APIs", "Optional external listing retrieval."],
            ["Google API / OAuth libraries", "Read-only Gmail application-update synchronization."],
            ["Ollama (llama3.2:3b)", "On-demand interview MCQ generation."],
            ["ReportLab", "Downloadable PDF recommendation summary."],
        ],
        widths=[2.0, 4.2], font_size=9.1,
    )
    add_para(
        doc,
        "The project manifests list the runtime dependencies. The repository "
        "also contains a local virtual environment and a Streamlit secrets "
        "configuration; secrets must remain outside source control. The system "
        "uses a browser for the client and a Python process for the server. "
        "No separate relational database server is bundled locally; the code "
        "uses Supabase-managed tables for selected user data.",
    )


def add_requirements_functional(doc):
    add_heading(doc, "2.3 Functional and Quality Requirements", 2)
    add_table(
        doc, ["Requirement", "Expected behavior", "Evidence / constraint"],
        [
            ["Account and profile", "Register, sign in and maintain profile attributes.",
             "Supabase configuration is required."],
            ["Search", "Filter available records by role and preferences.",
             "Sources may be sample or optional live feeds."],
            ["Recommendation", "Show score, eligibility and matching skills.",
             "Deterministic weights; no placement guarantee."],
            ["Resume analysis", "Extract text and detect listed skill tokens.",
             "Scanned image-only PDFs may not parse."],
            ["Application tracking", "Sync potential Gmail updates for review.",
             "Requires OAuth consent and configured storage."],
            ["Privacy and usability", "Explain data use and retain user control.",
             "Protect credentials and minimize stored data."],
        ],
        widths=[1.35, 2.7, 2.15], font_size=12,
    )
    add_para(
        doc,
        "The quality goals are clarity, reasonable responsiveness for a small "
        "student dataset, recoverable provider errors and transparent scoring. "
        "These are design expectations, not measured service-level guarantees. "
        "The UI should distinguish demonstration data from live listings and "
        "should require review before a potential email update is treated as "
        "an application status.",
    )


def add_architecture(doc, diagram):
    add_chapter(doc, 3, "System Design")
    add_heading(doc, "3.1 System Architecture", 2)
    add_figure(doc, diagram, "Figure 3.1: Logical architecture of InternAlign AI.", width=6.2)
    add_para(
        doc,
        "The presentation layer is a Streamlit application in app/main.py. It "
        "renders the welcome view, sidebar navigation, forms, data tables, "
        "metrics and charts. Application functions manage sign-in, profile "
        "loading, source aggregation, resume parsing and recommendations. "
        "Supporting modules separate recommendation rules, supervised "
        "classification, source adapters, career-readiness aggregation, Gmail "
        "tracking and OAuth handling.",
        size=11.2, line=1.25,
    )
    add_para(
        doc,
        "The data layer consists of the sample CSV files, external listing "
        "providers and Supabase. Adzuna and Jobicy are optional remote sources; "
        "their returned data are normalized before use. Supabase stores "
        "account-linked profiles, Gmail connection tokens (encrypted in the "
        "application workflow) and application records. The prototype does not "
        "claim a full normalized schema, event audit trail or independently "
        "verified vacancy database.",
        size=11.2, line=1.25,
    )
    add_table(
        doc, ["Layer", "Components", "Responsibility"],
        [
            ["Presentation", "Streamlit pages / Plotly",
             "Collect inputs and present results."],
            ["Business logic", "recommendation_engine, ml_model",
             "Compare skills, check eligibility and estimate a signal."],
            ["Integration", "internship_sources, Gmail OAuth/tracker",
             "Call providers and read application update metadata."],
            ["Persistence", "CSV / Supabase",
             "Supply sample listings and save selected user records."],
        ],
        widths=[1.1, 2.2, 2.9], font_size=8.7,
    )


def add_workflow(doc, diagrams):
    add_heading(doc, "3.1 System Architecture - Workflow and Data Flow", 2)
    add_figure(doc, diagrams[0], "Figure 3.2: Student workflow, from sign-in to progress tracking.", width=6.25)
    add_para(
        doc,
        "The student begins by authenticating, enters or updates profile "
        "attributes, then reviews the combined listings. Search is available "
        "before recommendation; the ranking view adds skill overlap, preferences "
        "and eligibility. The student can use the missing-skill list to decide "
        "whether to learn a skill, use the simulator to compare an optional "
        "skill set, and track application updates. Actions that need external "
        "services remain conditional on configuration and network access.",
        size=10.8, line=1.2, after=4,
    )
    add_figure(doc, diagrams[1], "Figure 3.3: Context-level flow among the student, application, providers and stores.", width=6.25)
    add_para(
        doc,
        "At the context level, profile and search criteria enter the application; "
        "listing feeds and stored user data are separate inputs. Outputs include "
        "ranked listings, readiness indicators and saved application records. "
        "Gmail synchronization uses the Gmail read-only scope and saves potential "
        "updates for user review. The diagram does not imply that the application "
        "verifies listing authenticity or makes hiring decisions.",
        size=10.7, line=1.2, after=0,
    )


def add_recommendation_design(doc, diagram):
    add_heading(doc, "3.2 Algorithms and Flowcharts - Recommendation", 2)
    add_figure(doc, diagram, "Figure 3.4: Recommendation and eligibility process.", width=5.8)
    add_table(
        doc, ["Signal", "Calculation in source", "Interpretation"],
        [
            ["Skill", "100 x |student skills ∩ required skills| / |required skills|",
             "0 if no required skill is listed."],
            ["Domain", "100 for preferred match or Any; otherwise 0",
             "Exact normalized label comparison."],
            ["Work mode", "100 for preferred match or Any; otherwise 0",
             "Exact normalized label comparison."],
            ["Combined", "0.80 x skill + 0.10 x domain + 0.10 x mode",
             "Rule-based score, not calibrated probability."],
            ["Eligibility", "Degree AND year AND experience checks",
             "Eligible rows sort before non-eligible rows."],
        ],
        widths=[1.0, 3.2, 2.0], font_size=8.9,
    )
    add_para(
        doc,
        "Skill names are lowercased, whitespace-normalized and mapped through "
        "a small synonym dictionary (for example, ML to machine learning). "
        "Required skills are split from the listing field. The ranked result "
        "contains the score, matched and missing skills, source, application "
        "link, and individual eligibility flags. It is therefore possible for "
        "a high-scoring but ineligible role to appear after eligible roles; "
        "ranking does not silently remove it. The fixed weights are transparent "
        "but have not been empirically optimized or validated for hiring outcomes.",
        size=10.7, line=1.2, after=0,
    )


def add_gap_design(doc, diagrams):
    add_heading(doc, "3.2 Algorithms and Flowcharts - Readiness Tools", 2)
    add_figure(doc, diagrams[0], "Figure 3.5: Skill-gap comparison for a selected internship.", width=5.85)
    add_para(
        doc,
        "The analysis takes the profile skill set and a selected listing's "
        "comma-separated required skills. It normalizes both sets, computes the "
        "intersection and difference, and displays compatibility as the "
        "intersection divided by required skills. An empty required-skill set "
        "returns zero rather than an undefined percentage. The output is a "
        "learning prompt, not a competency assessment.",
        size=10.6, line=1.18, after=2,
    )
    add_figure(doc, diagrams[1], "Figure 3.6: What-if comparison of current and hypothetical skill sets.", width=5.85)
    add_para(
        doc,
        "The simulator adds student-selected skills to a temporary copy and "
        "calculates current and simulated matches using the same function. The "
        "difference is shown as a delta. It does not change the stored profile "
        "automatically, confirm that a skill has been learned or predict a "
        "recruiter's decision.",
        size=10.6, line=1.18, after=0,
    )


def add_pseudocode(doc):
    add_chapter(doc, 4, "Implementation")
    add_heading(doc, "4.1 Pseudocode", 2)
    add_para(
        doc,
        "The following pseudocode abstracts the implemented flow in "
        "modules/recommendation_engine.py. It describes the rule-based ranking "
        "path; the separate LogisticRegression model is invoked afterward in "
        "the recommendation page.",
        size=11,
    )
    code = [
        "INPUT profile, listing_records",
        "FOR each listing:",
        "    required <- normalize(listing.skills)",
        "    current <- normalize(profile.skills)",
        "    matched <- intersection(current, required)",
        "    missing <- required minus matched",
        "    IF required is empty: skill_score <- 0",
        "    ELSE: skill_score <- 100 * size(matched) / size(required)",
        "    domain_score <- preference_match(profile.domains, listing.domain)",
        "    mode_score <- preference_match(profile.mode, listing.mode)",
        "    score <- 0.80*skill_score + 0.10*domain_score + 0.10*mode_score",
        "    degree_ok <- required_degree is Any OR normalized degrees equal",
        "    year_ok <- required_year is Any OR normalized years equal",
        "    experience_ok <- student_level >= required_level",
        "    eligible <- degree_ok AND year_ok AND experience_ok",
        "    save score, flags, matched, missing and explanation",
    ]
    table = doc.add_table(rows=1, cols=1)
    style_report_table(table)
    cell = table.cell(0, 0)
    for i, line in enumerate(code):
        paragraph = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run(line)
        set_run_font(run, 12, color=INK)
    add_para(doc, "END FOR", size=9.5, line=1.0, before=2, after=3)
    add_para(
        doc,
        "SORT records by (eligible descending, score descending). RETURN records.",
        size=9.5, line=1.0, after=7,
    )
    add_table(
        doc, ["Stage", "Purpose", "Output"],
        [
            ["Normalize", "Reduce simple spelling variation.",
             "Comparable skill tokens."],
            ["Compare", "Identify overlap and gaps.",
             "Skill percentage, matched and missing sets."],
            ["Score", "Apply profile preferences.",
             "Weighted rule score."],
            ["Gate and sort", "Report eligibility and ordering.",
             "Ranked list with reasons."],
        ],
        widths=[1.2, 2.65, 2.35], font_size=9,
    )
    add_para(
        doc,
        "The code does not perform collaborative filtering, learn user-user "
        "similarity or train a ranking-to-placement model. It has no interaction "
        "history suitable for matrix factorization. The algorithm is therefore "
        "best described as interpretable content/rule-based matching with an "
        "auxiliary supervised classifier.",
        size=10.5, line=1.18,
    )


def add_profile_resume(doc):
    add_heading(doc, "4.2 Implementation Details - Profile and Resume", 2)
    add_heading(doc, "Student Profile Management", 2)
    add_para(
        doc,
        "The profile form collects name, email, phone, college, degree, branch, "
        "year, experience level, CGPA, preferred location, work mode, skills and "
        "career interests. Selectable degrees include B.E., B.Tech., B.Sc., BCA, "
        "MCA and Other; year and experience are selected from finite lists. On "
        "submission, the app upserts the profile row in Supabase using user_id "
        "as the conflict key and updates Streamlit session state. Profile data "
        "are read after sign-in. Exceptions are reported to the user rather than "
        "being interpreted as successful saves.",
    )
    add_heading(doc, "Resume Analyzer", 2)
    add_para(
        doc,
        "The resume upload accepts PDF. PyMuPDF opens the uploaded bytes and "
        "extracts page text. A fixed skill vocabulary is searched with "
        "case-insensitive word-boundary regular expressions; matching names "
        "are displayed and can be added to the current session profile. The "
        "source also defines regular expressions for email, phone, name, college, "
        "degree, branch, year, CGPA and location, although the active upload "
        "screen currently calls text and skill extraction. This is keyword "
        "detection, not semantic resume parsing; layout, synonyms, image-only "
        "PDFs and false matches are limitations.",
    )
    add_table(
        doc, ["Input", "Processing", "Output / control"],
        [
            ["Profile form", "Validation by widgets; Supabase upsert",
             "Saved profile and session-state update."],
            ["Uploaded PDF", "Page text extraction; skill regex matching",
             "Extracted text, skills and opt-in add-to-profile action."],
        ],
        widths=[1.3, 2.8, 2.1], font_size=9.1,
    )
    add_para(
        doc,
        "Personal data should be limited to what is needed for recommendation. "
        "Uploaded resume text is held in Streamlit session state in the current "
        "flow; students should review extracted content before reusing it. The "
        "prototype does not claim OCR for scanned resumes or a human-resources "
        "grade parsing accuracy.",
        size=10.7, line=1.2,
    )


def add_search_recommendation(doc):
    add_heading(doc, "4.2 Implementation Details - Search and Recommendations", 2)
    add_heading(doc, "Internship Search and Source Integration", 2)
    add_para(
        doc,
        "A cached loader reads data/internships.csv and can call Adzuna for the "
        "search terms internship, intern and trainee, restricted to India, when "
        "both API credentials are configured in Streamlit secrets. It also "
        "requests Jobicy listings with internship type and India geography. "
        "Each adapter maps provider fields to a shared schema: company, role, "
        "skills, domain, work mode, location, apply URL, posted date and source. "
        "Descriptions are searched for a fixed keyword vocabulary. A source "
        "failure is recorded and surfaced while successful feeds and sample "
        "records remain available. Combined listings are cached for one hour.",
    )
    add_para(
        doc,
        "The search page filters by a case-insensitive company or role substring, "
        "domain, work mode and minimum stipend, then presents a table and count. "
        "Listings in the bundled CSV are demonstrations and are not represented "
        "as verified vacancies. Deduplication normalizes whitespace and case "
        "across role, company and location, retaining the first listing.",
    )
    add_heading(doc, "AI Recommendation System", 2)
    add_para(
        doc,
        "The recommender uses selected student skills, career interests, work "
        "mode, degree, year and experience. A synonym map handles a small set "
        "of aliases. The score is a weighted sum rather than an AI-generated "
        "ranking: skills contribute 80%, domain 10% and work mode 10%. "
        "Eligibility uses exact normalized degree/year comparisons unless the "
        "listing says Any, and an ordered Beginner/Intermediate/Advanced scale. "
        "Eligible records are sorted first, then by score. Recommendation "
        "cards expose the match breakdown, source, application link, matched "
        "skills, missing skills and eligibility reasons.",
    )
    add_para(
        doc,
        "The interface labels this as an AI recommendation feature, but the "
        "main ranking itself is deterministic and rule-based. The report uses "
        "“AI” as the product name and does not mischaracterize the ranking "
        "algorithm as a learned recommender.",
        italic=True, size=10.7,
    )


def add_ml_gap(doc):
    add_heading(doc, "4.2 Implementation Details - ML and Skill Gaps", 2)
    add_heading(doc, "Machine Learning Suitability Signal", 2)
    add_para(
        doc,
        "modules/ml_model.py loads a CSV with skill_match, domain_match, "
        "degree_match, year_match, experience_match and suitable columns. It "
        "splits the records 75:25 using a fixed random state and stratifies "
        "labels, then fits scikit-learn LogisticRegression with max_iter=1000. "
        "The returned object contains a binary class, positive-class model "
        "probability, held-out accuracy and classification report. In the "
        "recommendation page, the inputs are the rule engine's skill percentage "
        "and binary preference/eligibility flags.",
    )
    add_para(
        doc,
        "The bundled dataset is small and illustrative, not a labelled "
        "employment-outcome dataset; it contains no observed interview or "
        "placement events. Consequently, any accuracy computed from it is not "
        "evidence of generalization to real students, vacancies or protected "
        "groups. The displayed probability is not a chance of being hired. "
        "This limitation is central to responsible interpretation and prevents "
        "reporting an unverified accuracy percentage.",
    )
    add_heading(doc, "Skill Gap Analysis", 2)
    add_para(
        doc,
        "The gap page selects a role from the available DataFrame, parses its "
        "comma-separated Skills field and calls the shared calculate_match "
        "function. It shows a compatibility percentage, the intersecting "
        "skills and the set of missing requirements. This offers an actionable "
        "comparison for a student, but treats each listed skill equally and "
        "does not assess depth, recency, evidence or proficiency.",
    )
    add_table(
        doc, ["Component", "Model / method", "Boundary"],
        [
            ["Ranking", "Weighted skill/domain/work-mode rules",
             "No interaction-based training."],
            ["Classifier", "Logistic regression on local CSV features",
             "Illustrative labels; not hiring probability."],
            ["Gap analysis", "Set overlap and difference",
             "No skill proficiency or certification check."],
        ],
        widths=[1.25, 2.75, 2.2], font_size=9.1,
    )


def add_readiness_modules(doc):
    add_heading(doc, "4.2 Implementation Details - Readiness and Career Tools", 2)
    add_heading(doc, "What-If Simulator and Career Digital Twin", 2)
    add_para(
        doc,
        "The simulator obtains a list of extra skills selected by the student, "
        "unions these with current skills for a temporary scenario and compares "
        "the current and simulated skill percentages for a chosen listing. Its "
        "result is a delta that makes the possible effect of a skill choice "
        "visible. The hypothetical skill is not saved or treated as learned "
        "evidence. The career digital twin helper computes an average match "
        "across analyzed listings and counts common matched and missing skills. "
        "The interface explicitly labels readiness as an average indicator, "
        "not a hiring-success prediction.",
    )
    add_heading(doc, "Project Matching and Learning Roadmap", 2)
    add_para(
        doc,
        "Project Matching uses a fixed dictionary: Python, machine learning, "
        "deep learning, SQL and web development map to example project titles. "
        "The selected skill is a direct lookup; the feature does not score "
        "projects against a resume or search an external catalog. The roadmap "
        "also uses predefined sequences for Python, machine learning, deep "
        "learning, web development and SQL. Each path displays five ordered "
        "learning topics. These are starter suggestions, not a personalized "
        "adaptive curriculum or links to a validated course repository.",
    )
    add_heading(doc, "Input and output summary", 2)
    add_table(
        doc, ["Feature", "Input", "Output"],
        [
            ["What-if", "Current skills, extra selected skills, one listing",
             "Current score, scenario score and delta."],
            ["Career twin", "Current skills and all internship records",
             "Average readiness and frequent matched/missing skills."],
            ["Project matching", "One selected skill category",
             "Two static project suggestions."],
            ["Learning roadmap", "One selected topic",
             "Five ordered learning steps."],
        ],
        widths=[1.25, 2.65, 2.3], font_size=9,
    )
    add_para(
        doc,
        "Because these aids are deterministic and compact, their value is "
        "clarity and exploration rather than individualized instruction. "
        "Future work should connect each recommendation to evidence-based "
        "resources, assess proficiency and let students correct extraction "
        "errors before recommendations are recalculated.",
        size=10.8,
    )


def add_tracker_interview(doc):
    add_heading(doc, "4.2 Implementation Details - Interview and Tracking", 2)
    add_heading(doc, "Interview Preparation", 2)
    add_para(
        doc,
        "The interview page accepts a topic, difficulty and a count of five or "
        "ten questions. It calls a locally configured Ollama model "
        "(llama3.2:3b) with a JSON-only prompt, parses the response and validates "
        "question fields, four options, correct-answer membership, duplicate "
        "questions and requested count. Session state controls question index, "
        "answers, score and a rolling history of used question text. Generated "
        "content depends on the local model being available and may still need "
        "subject-matter review; the quiz score is practice feedback, not a "
        "formal assessment.",
    )
    add_heading(doc, "Application Tracker and Gmail", 2)
    add_para(
        doc,
        "The tracker obtains a Gmail read-only authorization through Google "
        "OAuth. The implementation uses encrypted OAuth state, a PKCE verifier "
        "and Fernet encryption for token material before storing the connection "
        "in a Supabase table. Gmail queries recent messages by a set of "
        "application/interview subject phrases, reads message metadata and "
        "maps subject text to provisional statuses such as Applied, Interview "
        "Invitation, Assessment Invitation, Shortlisted or Rejected. Message "
        "IDs are recorded in notes to avoid inserting duplicates. Detected "
        "emails are potential updates and the app explicitly asks students to "
        "review them.",
    )
    add_heading(doc, "Trust Analyzer and Analytics", 2)
    add_para(
        doc,
        "The inspected source contains source labels and listing links but no "
        "employer identity verification, reputation scoring, domain analysis "
        "or fraud-detection module. A Trust Analyzer therefore is not described "
        "as implemented. Analytics currently calculates total listings, "
        "applications and distinct domains, with charts for domain, work mode "
        "and application status from available records.",
    )
    add_table(
        doc, ["Module", "Evidence in project", "Important limitation"],
        [
            ["Interview quiz", "Ollama JSON generation and validation",
             "Model output can be inaccurate."],
            ["Application tracking", "Gmail read-only and Supabase records",
             "Subject matching can need manual correction."],
            ["Analytics", "Plotly counts and distributions",
             "Reflects available data only."],
            ["Trust analysis", "No corresponding module/page found",
             "Future enhancement only."],
        ],
        widths=[1.35, 2.7, 2.15], font_size=8.8,
    )


def add_results_welcome(doc, placeholders):
    add_chapter(doc, 5, "Results and Discussions")
    add_heading(doc, "5.1 Welcome Page and 5.2 Dashboard", 2)
    add_figure(
        doc, SCREENSHOTS["dashboard"],
        "Figure 5.1: InternAlign AI dashboard and welcome view.", width=5.3,
    )
    add_para(
        doc,
        "The dashboard greets the student and summarizes listing count, profile "
        "status and applications. Feature cards provide navigation to the main "
        "student workflows. Counts reflect the data available for that session, "
        "not independently verified vacancy totals.",
    )
    add_heading(doc, "5.3 Student Profile", 2)
    add_figure(
        doc, SCREENSHOTS["profile"],
        "Figure 5.2: Profile page; email and phone values are redacted.", width=5.3,
    )
    add_para(
        doc,
        "The profile stores academic attributes, skills and career preferences "
        "used in eligibility and ranking. The screenshot masks personal contact "
        "details; students should review saved values before using recommendations.",
    )


def add_results_resume_search(doc, placeholders):
    add_heading(doc, "5.4 Resume Analyzer", 2)
    add_figure(
        doc, SCREENSHOTS["resume"],
        "Figure 5.3: Resume Analyzer with the uploaded filename masked.", width=5.3,
    )
    add_para(
        doc,
        "The analyzer extracts PDF text and searches for predefined skill "
        "tokens. Recognized skills can be added to the profile. It does not "
        "measure proficiency, verify claims or reliably read scanned pages.",
    )
    add_heading(doc, "5.5 Internship Search", 2)
    add_figure(
        doc, SCREENSHOTS["search"],
        "Figure 5.4: Internship search filters and listing results.", width=5.3,
    )
    add_para(
        doc,
        "Search accepts a role or company fragment and filters by domain, work "
        "mode and minimum stipend. Results include demonstration rows and may "
        "include source-labelled provider data; students should verify each "
        "opportunity at its original application URL.",
    )


def add_results_rec_gap(doc, placeholders):
    add_heading(doc, "5.6 AI Recommendations and 5.7 Skill Gap Analysis", 2)
    add_figure(
        doc, SCREENSHOTS["recommendations"],
        "Figure 5.5: Recommendation summary and top ranked internship.", width=5.3,
    )
    add_para(
        doc,
        "Recommendations show eligibility and match summaries with supporting "
        "skill and source details. The ranking is rule-based; the separately "
        "shown classifier uses illustrative data and is not a hiring probability.",
    )
    add_para(
        doc,
        "The page compares matched and missing skill tokens for a selected role. "
        "This indicates keyword overlap, not verified competence.",
    )


def add_results_other(doc, placeholders):
    add_heading(doc, "5.8 What-If Simulator and 5.9 Learning Roadmap", 2)
    add_para(
        doc,
        "The simulator compares current and hypothetical skill-match values "
        "without changing the saved profile. The roadmap displays predefined "
        "learning steps; its static content limits personalization.",
    )
    add_heading(doc, "5.10 Application Tracker and Analytics", 2)
    add_side_by_side_figures(
        doc,
        [
            (SCREENSHOTS["tracker"],
             "Figure 5.6: Gmail-backed tracker; account identifiers masked."),
            (SCREENSHOTS["analytics"],
             "Figure 5.7: Internship analytics dashboard."),
        ],
    )
    add_para(
        doc,
        "With user consent, potential Gmail application updates can be saved to "
        "Supabase for review. Analytics summarizes available listings by domain "
        "and work mode. Screenshot values are a captured demonstration state, "
        "not an evaluation result.",
    )
    add_table(
        doc, ["Validation area", "Evidence", "What it does not establish"],
        [
            ["Source adapter tests", "Mock responses, provider failure and filtering cases.",
             "Real API uptime or listing freshness."],
            ["Recommendation tests", "Ranked output and retained source/apply metadata.",
             "Placement outcomes or fairness."],
            ["Manual feature inspection", "UI paths exist in app/main.py.",
             "End-to-end correctness for every cloud configuration."],
        ],
        widths=[1.35, 2.75, 2.1], font_size=12,
    )


def add_conclusion(doc):
    add_chapter(doc, 6, "Conclusion and Future Enhancement")
    add_heading(doc, "6.1 Conclusion", 2)
    for text in [
        "InternAlign AI demonstrates an integrated, student-facing approach to "
        "internship discovery and readiness. It combines profile management, "
        "search, multi-source listing normalization, skill-based ranking, "
        "eligibility checks, resume keyword extraction, career readiness "
        "summaries, a what-if simulator, preparation tools, Gmail update "
        "tracking and analytics in a single Python/Streamlit prototype.",
        "The recommendation pathway is interpretable: skills are normalized "
        "with a small synonym map, overlap is converted into a percentage, "
        "domain and work mode contribute smaller preference scores, and degree, "
        "year and experience are checked independently. The final ordering "
        "places eligible listings before ineligible listings and then sorts "
        "by the weighted score. Missing skills are surfaced as potential "
        "learning needs. The scenario tool reuses the same overlap calculation "
        "to compare current and hypothetical skills without changing the saved "
        "profile.",
        "A LogisticRegression classifier supplies an additional label and "
        "model score, but its small illustrative data are not validated against "
        "real hiring outcomes. The implementation therefore does not justify "
        "claims of accuracy, fairness, job placement or employer trust. Likewise, "
        "the sample CSV is demonstrative, API listings may be stale, the resume "
        "analyzer is keyword-based, and Gmail subject classification may need "
        "human review.",
        "As a societal mini project, the system's value lies in reducing "
        "information fragmentation and making skill requirements easier to "
        "inspect, particularly for students who lack structured career "
        "guidance. It should remain an assistive tool that preserves student "
        "choice, treats personal data carefully and directs users to verify "
        "opportunities at their original sources. Wider evaluation with "
        "consenting students, verified listings and transparent outcome metrics "
        "is necessary before describing it as an effective placement system.",
    ]:
        add_para(doc, text)


def add_future_one(doc):
    add_chapter(doc, 6, "Conclusion and Future Enhancement")
    add_heading(doc, "6.2 Potential Improvements in Future", 2)
    improvements = [
        ("1. Real-Time Internship Data Integration",
         "Replace periodic provider polling with source-aware refresh, freshness "
         "timestamps, pagination, retries and schema validation. Keep original "
         "listing URLs and surface expiry or provider errors so students can "
         "distinguish live records from cached demonstrations."),
        ("2. Advanced AI-Based Recommendation Model",
         "Collect consented interaction and outcome signals, establish a "
         "reproducible baseline, and evaluate ranking with task-appropriate "
         "offline and user-centred metrics. Any learned model should preserve "
         "eligibility explanations, audit subgroup impacts and avoid treating "
         "synthetic labels as ground truth."),
        ("3. Automated Resume Intelligence and Skill Extraction",
         "Add OCR for scanned PDFs, semantic skill/entity extraction, confidence "
         "scores and evidence spans. Let students correct fields and control "
         "what is retained; evaluate extraction quality on consented, "
         "representative resumes before automation."),
        ("4. Personalized Learning and Career Guidance Integration",
         "Link a missing skill to reviewed courses, practice tasks and "
         "milestones. Adapt recommendations to goals, prerequisites and "
         "demonstrated proficiency while retaining the student's ability to "
         "choose an alternate route."),
        ("5. Permanent Database Integration",
         "Extend the existing Supabase use with documented migrations, "
         "normalized relational entities, retention rules, backups and access "
         "policies. Keep durable user preferences and application history "
         "distinct from cached listings and short-lived session state."),
    ]
    for title, body in improvements:
        add_heading(doc, title, 2)
        add_para(doc, body, size=11.2, line=1.25, after=4)


def add_future_two(doc):
    add_heading(doc, "6.2 Potential Improvements in Future", 2)
    add_table(
        doc, ["Enhancement", "Planned direction"],
        [
            ["1. Real-Time Internship Data Integration",
             "Add refresh timestamps, pagination, retries, expiry checks and source-aware error handling."],
            ["2. Advanced AI-Based Recommendation Model",
             "Evaluate consented, representative feedback with suitable ranking metrics and subgroup audits."],
            ["3. Automated Resume Intelligence and Skill Extraction",
             "Add OCR, semantic extraction, confidence scores and student correction of extracted evidence."],
            ["4. Personalized Learning and Career Guidance Integration",
             "Connect gaps to reviewed courses, practice tasks, prerequisites and measurable milestones."],
            ["5. Permanent Database Integration",
             "Document migrations, normalized entities, access policies, backups and retention rules."],
            ["6. Smart Notification System",
             "Offer opt-in, deduplicated alerts for relevant roles, closing dates and reviewed status changes."],
            ["7. Advanced Internship Trust Verification",
             "Show verifiable provenance and freshness evidence, uncertainty and an appeal or correction path."],
            ["8. Student Feedback-Based Recommendations",
             "Use optional relevance feedback, monitor drift and let students inspect or reset personalization."],
            ["9. Mobile Application Development",
             "Extend the responsive interface with accessible, secure cross-platform or native clients."],
            ["10. Multilingual Support",
             "Provide reviewed Kannada and other Indian-language translations while retaining original role terms."],
        ],
        widths=[1.9, 4.3], font_size=12,
    )
    add_heading(doc, "Societal and responsible-use considerations", 2)
    add_para(
        doc,
        "Future evaluation should include students with varied backgrounds, "
        "explain recommendations, permit correction of personal data and avoid "
        "protected-attribute shortcuts. Collection must be consent-based; the "
        "tool must not replace placement staff or direct employer verification.",
    )


def add_references(doc):
    add_heading(doc, "REFERENCES", 1)
    references = [
        "[1] G. Adomavicius and A. Tuzhilin, “Toward the next generation of "
        "recommender systems: a survey of the state-of-the-art and possible "
        "extensions,” IEEE Transactions on Knowledge and Data Engineering, "
        "vol. 17, no. 6, pp. 734-749, 2005. "
        "https://doi.org/10.1109/TKDE.2005.99",
        "[2] R. Burke, “Hybrid recommender systems: survey and experiments,” "
        "User Modeling and User-Adapted Interaction, vol. 12, no. 4, "
        "pp. 331-370, 2002. https://doi.org/10.1023/A:1021240730564",
        "[3] J. B. Schafer, J. A. Konstan, and J. Riedl, “E-commerce "
        "recommendation applications,” Data Mining and Knowledge Discovery, "
        "vol. 5, nos. 1-2, pp. 115-153, 2001. "
        "https://doi.org/10.1023/A:1009804230409",
        "[4] J. L. Herlocker, J. A. Konstan, L. G. Terveen, and J. T. Riedl, "
        "“Evaluating collaborative filtering recommender systems,” ACM "
        "Transactions on Information Systems, vol. 22, no. 1, pp. 5-53, 2004. "
        "https://doi.org/10.1145/963770.963772",
        "[5] Y. Koren, R. Bell, and C. Volinsky, “Matrix factorization "
        "techniques for recommender systems,” Computer, vol. 42, no. 8, "
        "pp. 30-37, 2009. https://doi.org/10.1109/MC.2009.263",
        "[6] A. Gunawardana and G. Shani, “A survey of accuracy evaluation "
        "metrics of recommendation tasks,” Journal of Machine Learning "
        "Research, vol. 10, pp. 2935-2962, 2009. "
        "https://www.jmlr.org/papers/v10/gunawardana09a.html",
        "[7] J. Bobadilla, F. Ortega, A. Hernando, and A. Gutiérrez, "
        "“Recommender systems survey,” Knowledge-Based Systems, vol. 46, "
        "pp. 109-132, 2013. "
        "https://doi.org/10.1016/j.knosys.2013.03.012",
        "[8] J. K. Tarus, Z. Niu, and G. Mustafa, “Knowledge-based "
        "recommendation: a review of ontology-based recommender systems for "
        "e-learning,” Artificial Intelligence Review, vol. 50, pp. 21-48, "
        "2018. https://doi.org/10.1007/s10462-017-9539-5",
        "[9] M. Kunaver and T. Požrl, “Diversity in recommender systems - "
        "A survey,” Knowledge-Based Systems, vol. 123, pp. 154-162, 2017. "
        "https://doi.org/10.1016/j.knosys.2017.02.009",
        "[10] Y. Zhang and X. Chen, “Explainable recommendation: a survey and "
        "new perspectives,” Foundations and Trends in Information Retrieval, "
        "vol. 14, no. 1, pp. 1-101, 2020. "
        "https://doi.org/10.1561/1500000066",
    ]
    table = doc.add_table(rows=5, cols=2)
    style_report_table(table)
    table.autofit = False
    for column in table.columns:
        column.width = Inches(3.1)
    for index, reference in enumerate(references):
        row_index, column_index = index % 5, index // 5
        cell = table.cell(row_index, column_index)
        cell.width = Inches(3.1)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.space_after = Pt(4)
        paragraph.paragraph_format.left_indent = Inches(0.16)
        paragraph.paragraph_format.first_line_indent = Inches(-0.16)
        set_run_font(paragraph.add_run(reference), size=12, color=INK)


def build():
    ASSETS.mkdir(parents=True, exist_ok=True)
    diagrams = make_diagrams()
    doc = new_report_document()
    configure_doc(doc)
    doc.core_properties.title = (
        "InternAlign AI - Personalized and Adaptive Internship Recommendation System"
    )
    doc.core_properties.subject = "Societal Based Mini Project, 24AIM57"
    doc.core_properties.author = "Project Team"
    doc.core_properties.keywords = (
        "InternAlign AI, internship recommendation, skill matching"
    )

    pages = [
        add_cover,
        add_certificate,
        add_acknowledgement,
        add_abstract,
        add_contents,
        add_lists,
        add_intro,
        add_literature_survey,
        add_existing,
        add_proposed,
        add_societal_context,
        add_scope_constraints,
        add_requirements_hardware,
        add_requirements_software,
        add_requirements_functional,
        lambda d: add_architecture(d, diagrams[0]),
        lambda d: add_workflow(d, diagrams[1:3]),
        lambda d: add_recommendation_design(d, diagrams[3]),
        lambda d: add_gap_design(d, diagrams[4:6]),
        add_pseudocode,
        add_profile_resume,
        add_search_recommendation,
        add_ml_gap,
        add_readiness_modules,
        add_tracker_interview,
        lambda d: add_results_welcome(d, []),
        lambda d: add_results_resume_search(d, []),
        lambda d: add_results_rec_gap(d, []),
        lambda d: add_results_other(d, []),
        add_conclusion,
        add_future_two,
        add_references,
    ]
    if len(pages) != 32:
        raise ValueError(f"Expected 32 report pages, got {len(pages)}")
    for index, render_page in enumerate(pages):
        render_page(doc)
        if index < len(pages) - 1:
            page_break(doc)
    doc.save(OUTPUT)
    build_pdf_from_docx(OUTPUT)
    print(f"saved={OUTPUT}")
    print(f"pdf={PDF_OUTPUT}")
    print(f"explicit_pages={len(pages)}")
    print(f"abstract_words={getattr(doc, '_abstract_word_count', 'unknown')}")


def build_pdf_from_docx(source):
    source_doc = Document(source)
    font_regular = Path(r"C:\Windows\Fonts\times.ttf")
    font_bold = Path(r"C:\Windows\Fonts\timesbd.ttf")
    font_italic = Path(r"C:\Windows\Fonts\timesi.ttf")
    font_bold_italic = Path(r"C:\Windows\Fonts\timesbi.ttf")
    if font_regular.exists():
        pdfmetrics.registerFont(TTFont("ReportTimes", str(font_regular)))
        if font_bold.exists():
            pdfmetrics.registerFont(TTFont("ReportTimes-Bold", str(font_bold)))
        if font_italic.exists():
            pdfmetrics.registerFont(TTFont("ReportTimes-Italic", str(font_italic)))
        if font_bold_italic.exists():
            pdfmetrics.registerFont(TTFont("ReportTimes-BoldItalic", str(font_bold_italic)))
        pdfmetrics.registerFontFamily(
            "ReportTimes",
            normal="ReportTimes",
            bold="ReportTimes-Bold" if font_bold.exists() else "ReportTimes",
            italic="ReportTimes-Italic" if font_italic.exists() else "ReportTimes",
            boldItalic="ReportTimes-BoldItalic" if font_bold_italic.exists() else "ReportTimes",
        )
        base_font = "ReportTimes"
    else:
        base_font = "Times-Roman"

    body = ParagraphStyle(
        "ReportBody", fontName=base_font, fontSize=12, leading=18,
        alignment=TA_JUSTIFY, spaceAfter=6, textColor=colors.black,
    )
    heading16 = ParagraphStyle(
        "ReportHeading16", parent=body, fontName=base_font,
        fontSize=16, leading=19, alignment=TA_CENTER,
        textColor=colors.black, spaceBefore=7, spaceAfter=5,
    )
    heading14 = ParagraphStyle(
        "ReportHeading14", parent=body, fontName=base_font,
        fontSize=14, leading=17, alignment=TA_LEFT,
        textColor=colors.black, spaceBefore=5, spaceAfter=5,
    )
    small = ParagraphStyle(
        "ReportSmall", parent=body, fontSize=12, leading=18,
        alignment=TA_JUSTIFY, spaceAfter=1,
    )
    story = []
    image_number = 0
    embedded_image_paths = []
    for element in source_doc._element.body.iterchildren():
        if isinstance(element, CT_P):
            para = __import__("docx.text.paragraph", fromlist=["Paragraph"]).Paragraph(
                element, source_doc
            )
            if para._p.xpath(".//w:br[@w:type='page']"):
                story.append(PageBreak())
                continue
            text = para.text.strip()
            drawing = para._p.xpath(".//w:drawing")
            if drawing:
                for blip in para._p.xpath(".//a:blip"):
                    rel_id = blip.get(qn("r:embed"))
                    if not rel_id:
                        continue
                    image_number += 1
                    part = source_doc.part.related_parts[rel_id]
                    image_path = ASSETS / f"pdf_embed_{image_number}.png"
                    embedded_image_paths.append(image_path)
                    with Image.open(BytesIO(part.blob)) as embedded_image:
                        embedded_image.convert("RGB").save(image_path, format="PNG")
                    image = PdfImage(str(image_path))
                    image._restrictSize(6.2 * inch, 3.5 * inch)
                    story.extend([image, Spacer(1, 2)])
            if text:
                runs = []
                for run in para.runs:
                    value = escape(run.text).replace("\n", "<br/>")
                    if not value:
                        continue
                    if run.bold:
                        value = f"<b>{value}</b>"
                    if run.italic:
                        value = f"<i>{value}</i>"
                    runs.append(value)
                rich_text = "".join(runs) if runs else escape(text)
                max_size = max(
                    (run.font.size.pt for run in para.runs if run.font.size),
                    default=12,
                )
                has_bold = any(run.bold for run in para.runs)
                if max_size >= 15.5:
                    style = heading16
                    rich_text = f"<b>{rich_text}</b>"
                elif max_size >= 13.5 and has_bold:
                    style = heading14
                    rich_text = f"<b>{rich_text}</b>"
                elif max_size <= 10.5:
                    style = small
                else:
                    line_spacing = para.paragraph_format.line_spacing
                    leading = 18
                    if isinstance(line_spacing, (int, float)) and 0 < line_spacing <= 3:
                        leading = 12 * line_spacing
                    style = ParagraphStyle(
                        "ReportParagraph", parent=body, leading=leading
                    )
                if para.alignment == WD_ALIGN_PARAGRAPH.CENTER:
                    style = ParagraphStyle("center", parent=style, alignment=TA_CENTER)
                elif para.alignment == WD_ALIGN_PARAGRAPH.RIGHT:
                    style = ParagraphStyle("right", parent=style, alignment=TA_RIGHT)
                if para.style and para.style.name.startswith("List Bullet"):
                    rich_text = "&#8226; " + rich_text
                story.append(PdfParagraph(rich_text, style))
            else:
                story.append(Spacer(1, 2))
        elif isinstance(element, CT_Tbl):
            table = __import__("docx.table", fromlist=["Table"]).Table(
                element, source_doc
            )
            data = []
            has_header = bool(
                table.rows
                and table.rows[0]._tr.trPr is not None
                and table.rows[0]._tr.trPr.find(qn("w:tblHeader")) is not None
            )
            for row_index, row in enumerate(table.rows):
                data_row = []
                for cell in row.cells:
                    paragraphs = []
                    for cell_para in cell.paragraphs:
                        for blip in cell_para._p.xpath(".//a:blip"):
                            rel_id = blip.get(qn("r:embed"))
                            if not rel_id:
                                continue
                            image_number += 1
                            part = source_doc.part.related_parts[rel_id]
                            image_path = ASSETS / f"pdf_embed_{image_number}.png"
                            embedded_image_paths.append(image_path)
                            with Image.open(BytesIO(part.blob)) as embedded_image:
                                embedded_image.convert("RGB").save(image_path, format="PNG")
                            pdf_image = PdfImage(str(image_path))
                            pdf_image._restrictSize(
                                (6.27 / len(table.columns) - 0.15) * inch,
                                3.5 * inch,
                            )
                            paragraphs.append(pdf_image)
                        cell_text = escape(cell_para.text).replace("\n", "<br/>")
                        if cell_text:
                            cell_style = small
                            if has_header and row_index == 0:
                                cell_style = ParagraphStyle(
                                    "ReportTableHeader",
                                    parent=small,
                                    fontName=(
                                        "ReportTimes-Bold"
                                        if "ReportTimes-Bold" in pdfmetrics.getRegisteredFontNames()
                                        else base_font
                                    ),
                                    textColor=colors.black,
                                    alignment=TA_CENTER,
                                )
                            paragraphs.append(PdfParagraph(cell_text, cell_style))
                    data_row.append(paragraphs or [PdfParagraph("", small)])
                data.append(data_row)
            if data:
                cols = len(data[0])
                widths = [
                    (column.width / 914400 * inch)
                    if column.width else 6.27 * inch / cols
                    for column in table.columns
                ]
                pdf_table = PdfTable(
                    data, colWidths=widths, repeatRows=1 if has_header else 0,
                    hAlign="CENTER",
                )
                commands = [
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
                pdf_table.setStyle(TableStyle(commands))
                story.extend([pdf_table, Spacer(1, 4)])

    def page_matter(canvas, doc_template):
        canvas.saveState()
        width, height = A4
        canvas.setFont(base_font, 12)
        canvas.setFillColor(colors.black)
        canvas.drawCentredString(
            width / 2, height - 0.65 * inch,
            "NEW HORIZON COLLEGE OF ENGINEERING | InternAlign AI",
        )
        canvas.drawCentredString(
            width / 2, 0.35 * inch,
            f"InternAlign AI | Page {doc_template.page}",
        )
        canvas.restoreState()

    pdf = SimpleDocTemplate(
        str(PDF_OUTPUT), pagesize=A4,
        rightMargin=1 * inch, leftMargin=1 * inch,
        topMargin=1 * inch, bottomMargin=1 * inch,
        title=source_doc.core_properties.title,
        author=source_doc.core_properties.author,
    )
    pdf.build(story, onFirstPage=page_matter, onLaterPages=page_matter)
    for image_path in embedded_image_paths:
        if image_path.exists():
            image_path.unlink()


if __name__ == "__main__":
    build()
