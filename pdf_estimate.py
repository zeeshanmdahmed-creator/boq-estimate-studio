"""
pdf_estimate.py — Branded PDF estimate for York Infra (reportlab).

build_estimate_pdf(...) returns PDF bytes ready for a download button.
"""

import io
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from boq_engine import amount_in_words, indian_format, rupees

BRAND_DARK = colors.HexColor("#1A1A1A")
BRAND_ORANGE = colors.HexColor("#FF7A00")
BRAND_CREAM = colors.HexColor("#F5EFE6")
BRAND_MUTED = colors.HexColor("#A8A29E")

TERMS = [
    "This estimate is valid for 30 days from the date above.",
    "Rates are approximate and based on quantities shown; final billing will be as per actual measurement on site.",
    "Taxes (GST etc.) are extra as applicable, unless stated otherwise.",
    "Payment schedule: 40% advance, 30% on structural completion, 20% on finishing stage, 10% on handover.",
    "Work beyond the scope listed above will be charged extra at mutually agreed rates.",
    "Client to provide water and electricity at site during construction.",
]


def build_estimate_pdf(project_name, client_name, client_address, estimate_no,
                       items, estimate_date=None):
    """
    items: list of dicts {item, qty, unit, rate} — amount computed here.
    Returns PDF bytes.
    """
    estimate_date = estimate_date or date.today()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
        title=f"York Infra Estimate {estimate_no}", author="York Infra",
    )
    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("title", parent=styles["Title"], fontName="Times-Bold",
                             fontSize=24, textColor=BRAND_DARK, spaceAfter=2)
    s_sub = ParagraphStyle("sub", parent=styles["Normal"], fontName="Helvetica",
                           fontSize=9, textColor=BRAND_MUTED, alignment=1, spaceAfter=8)
    s_head = ParagraphStyle("head", parent=styles["Heading2"], fontName="Helvetica-Bold",
                            fontSize=11, textColor=BRAND_DARK, spaceBefore=10, spaceAfter=4)
    s_body = ParagraphStyle("body", parent=styles["Normal"], fontName="Helvetica",
                            fontSize=9.5, leading=13.5, textColor=BRAND_DARK)
    s_small = ParagraphStyle("small", parent=s_body, fontSize=8.5, leading=12)

    story = []
    story.append(Paragraph("YORK INFRA", s_title))
    story.append(Paragraph("DESIGN &nbsp;|&nbsp; BUILD &nbsp;|&nbsp; INTERIORS &nbsp;&nbsp;·&nbsp;&nbsp; Hyderabad", s_sub))

    meta = [
        ["Estimate No.", str(estimate_no), "Date", estimate_date.strftime("%d %B %Y")],
        ["Project", project_name or "-", "Prepared for", client_name or "-"],
        ["", "", "Address", client_address or "-"],
    ]
    meta_table = Table(meta, colWidths=[28 * mm, 58 * mm, 28 * mm, 58 * mm])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BRAND_CREAM),
        ("BOX", (0, 0), (-1, -1), 0.6, BRAND_ORANGE),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Bill of Quantities & Estimate", s_head))
    rows = [["S.No", "Item", "Qty", "Unit", "Rate (Rs.)", "Amount (Rs.)"]]
    grand_total = 0.0
    for i, it in enumerate(items, start=1):
        qty = float(it.get("qty", 0) or 0)
        rate = float(it.get("rate", 0) or 0)
        amount = qty * rate
        grand_total += amount
        rows.append([
            str(i),
            str(it.get("item", "")),
            indian_format(qty, 2),
            str(it.get("unit", "")),
            indian_format(rate, 2),
            indian_format(amount, 2),
        ])
    rows.append(["", "GRAND TOTAL", "", "", "", indian_format(grand_total, 2)])

    boq_table = Table(rows, colWidths=[12 * mm, 62 * mm, 24 * mm, 16 * mm, 28 * mm, 32 * mm],
                      repeatRows=1)
    boq_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("ALIGN", (4, 0), (5, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -2), 0.4, colors.HexColor("#D6D0C4")),
        ("BACKGROUND", (0, -1), (-1, -1), BRAND_CREAM),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (0, -1), (-1, -1), 1.0, BRAND_ORANGE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(boq_table)
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(
        f"<b>Grand Total: {rupees(grand_total, 2)}</b> &nbsp; "
        f"(Rupees {amount_in_words(grand_total)} Only)", s_body))

    story.append(Paragraph("Payment Schedule", s_head))
    schedule = [["Stage", "When", "%", "Amount (Rs.)"]]
    stages = [("Advance", "On confirmation of work", 40),
              ("Structural", "On completion of structure", 30),
              ("Finishing", "On finishing stage", 20),
              ("Handover", "On final handover", 10)]
    for name, when, pct in stages:
        schedule.append([name, when, f"{pct}%", indian_format(grand_total * pct / 100.0, 2)])
    sched_table = Table(schedule, colWidths=[32 * mm, 72 * mm, 16 * mm, 54 * mm])
    sched_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D6D0C4")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(sched_table)

    story.append(Paragraph("Terms & Conditions", s_head))
    for term in TERMS:
        story.append(Paragraph(f"• &nbsp;{term}", s_small))

    story.append(Spacer(1, 10 * mm))
    sign = [["For YORK INFRA", "Accepted by Client"],
            ["", ""],
            ["(Signature & Seal)", "(Signature & Date)"]]
    sign_table = Table(sign, colWidths=[80 * mm, 80 * mm])
    sign_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 1), (-1, 1), 14),
    ]))
    story.append(sign_table)
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(
        "Estimates are approximate; quantities and rates to be verified on site before execution.",
        ParagraphStyle("foot", parent=s_small, textColor=BRAND_MUTED, alignment=1)))

    doc.build(story)
    return buffer.getvalue()
