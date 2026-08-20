"""
InfoPilot - Document Generation Utility
Step 3a: LLM-drafted Markdown document → formatted PDF via ReportLab

Exposes:
    generate_document(doc_type, fields) -> bytes  (PDF bytes)
    SUPPORTED_DOC_TYPES                                 (dict of available templates)
"""

import os
import io
from datetime import datetime
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_MODEL = "openai/gpt-oss-120b"

SUPPORTED_DOC_TYPES = {
    "bug_report":       "Infotainment Bug Report",
    "feature_request":  "Feature Request",
    "service_ticket":   "Dealer Service Ticket",
    "release_notes":    "Software Update Release Notes",
}

DOC_PROMPTS = {
    "bug_report": """
Draft a clear, structured Infotainment Bug Report.
Details:
- Reported By: {reporter_name}
- Vehicle Model: {vehicle_model}
- Software Version: {software_version}
- Feature Affected: {feature_affected}
- Steps to Reproduce: {steps_to_reproduce}
- Expected Behavior: {expected_behavior}
- Actual Behavior: {actual_behavior}
- Severity: {severity}

Include: summary, environment details, numbered reproduction steps, expected vs actual behavior,
severity/priority assessment, and a suggested next action for the engineering team.
Output clean plain text for PDF.
""",

    "feature_request": """
Draft a structured Feature Request document for a car infotainment system.
Details:
- Requested By: {requester_name}
- Feature Title: {feature_title}
- Problem It Solves: {problem_statement}
- Proposed Behavior: {proposed_behavior}
- Target Users: {target_users}
- Priority: {priority}

Include: summary, motivation/user story, proposed UX behavior, acceptance criteria as a
numbered list, and priority justification. Output clean plain text for PDF.
""",

    "service_ticket": """
Draft a Dealer Service Ticket for an infotainment system issue.
Details:
- Customer Name: {customer_name}
- Vehicle Model: {vehicle_model}
- VIN: {vin}
- Issue Description: {issue_description}
- First Noticed: {first_noticed}
- Preferred Appointment: {preferred_date}
- Dealer Location: {dealer_location}

Include: customer + vehicle details, issue summary, diagnostic notes section (left blank for
technician), and appointment details. Output clean plain text for PDF.
""",

    "release_notes": """
Draft Software Update Release Notes for a car infotainment system update.
Details:
- Version Number: {version_number}
- Release Date: {release_date}
- New Features: {new_features}
- Bug Fixes: {bug_fixes}
- Known Issues: {known_issues}

Format as: New Features (numbered list), Improvements, Bug Fixes (numbered list),
Known Issues, and Update Instructions. Output clean plain text for PDF.
""",
}


# ─── LLM document drafting ────────────────────────────────────────────────────

def draft_document_text(doc_type: str, fields: dict) -> str:
    """Ask Groq to draft the legal document text from template + user fields."""
    if doc_type not in DOC_PROMPTS:
        raise ValueError(f"Unsupported doc type: {doc_type}")

    template = DOC_PROMPTS[doc_type]
    try:
        prompt = template.format(**fields)
    except KeyError as e:
        raise ValueError(f"Missing required field for {doc_type}: {e}")

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a technical writer drafting internal automotive software "
                    "documents. Output only the document text. No preamble, no markdown "
                    "backticks. Use clear section headings in ALL CAPS. Number all lists. "
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=2048,
    )
    return response.choices[0].message.content


# ─── PDF rendering with ReportLab ────────────────────────────────────────────

def text_to_pdf(title: str, document_text: str) -> bytes:
    """Render a plain-text legal document into a nicely formatted PDF."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
    )
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
        leftMargin=2.5 * cm,
        rightMargin=2.5 * cm,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Title"],
        fontSize=16,
        spaceAfter=6,
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#1a1a2e"),
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=11,
        spaceBefore=14,
        spaceAfter=4,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#16213e"),
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=16,
        spaceAfter=6,
        alignment=TA_JUSTIFY,
        fontName="Helvetica",
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontSize=8,
        textColor=colors.grey,
        alignment=TA_CENTER,
    )

    story = []

    # Header
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("NYAYAFLOW", ParagraphStyle(
        "Brand", fontSize=9, alignment=TA_CENTER,
        textColor=colors.HexColor("#e63946"), fontName="Helvetica-Bold",
        spaceAfter=2,
    )))
    story.append(Paragraph(title.upper(), title_style))
    story.append(Paragraph(
        f"Generated on: {datetime.now().strftime('%d %B %Y, %I:%M %p IST')}",
        meta_style,
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#e63946")))
    story.append(Spacer(1, 0.4 * cm))

    # Body: parse lines and apply styles
    lines = document_text.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            story.append(Spacer(1, 0.2 * cm))
            continue
        # ALL CAPS lines → section heading
        if line.isupper() and len(line) > 3:
            story.append(Paragraph(line, heading_style))
        # Numbered clauses
        elif line[0].isdigit() and (line[1] in (".", ")") or (len(line) > 2 and line[2] in (".", ")"))):
            story.append(Paragraph(line, body_style))
        else:
            story.append(Paragraph(line, body_style))

    # Footer disclaimer
    story.append(Spacer(1, 0.5 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(
        "Generated by InfoPilot AI as a starting draft — please review before submitting "
        "to engineering, service, or product teams.",
        ParagraphStyle(
            "Disclaimer", fontSize=8, textColor=colors.grey,
            alignment=TA_CENTER, leading=12,
        ),
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


# ─── Public interface ─────────────────────────────────────────────────────────

def generate_document(doc_type: str, fields: dict) -> bytes:
    """
    Full pipeline: fields → LLM draft → PDF bytes.
    Returns PDF as bytes for Flask to send as a file download.
    """
    title       = SUPPORTED_DOC_TYPES.get(doc_type, "Document")
    doc_text    = draft_document_text(doc_type, fields)
    pdf_bytes   = text_to_pdf(title, doc_text)
    return pdf_bytes
