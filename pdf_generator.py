import io
import os
from typing import Dict, Any
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def register_fonts():
    """
    Registers a Unicode font that supports both Latin (English) and Devanagari (Marathi) glyphs.
    Prefers the bundled Mukta font from data/fonts/, falls back to system Arial Unicode MS or Helvetica.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fonts_dir = os.path.join(base_dir, "data", "fonts")
    
    mukta_reg = os.path.join(fonts_dir, "Mukta-Regular.ttf")
    mukta_bold = os.path.join(fonts_dir, "Mukta-Bold.ttf")

    if os.path.exists(mukta_reg):
        try:
            pdfmetrics.registerFont(TTFont("ArogyaUnicode", mukta_reg))
            pdfmetrics.registerFont(TTFont("ArogyaUnicode-Bold", mukta_bold if os.path.exists(mukta_bold) else mukta_reg))
            return "ArogyaUnicode", "ArogyaUnicode-Bold"
        except Exception as e:
            print(f"[ArogyaAI] Mukta font registration error: {e}")

    # Fallback to system fonts on macOS
    sys_arial = "/Library/Fonts/Arial Unicode.ttf"
    if os.path.exists(sys_arial):
        try:
            pdfmetrics.registerFont(TTFont("ArogyaUnicode", sys_arial))
            pdfmetrics.registerFont(TTFont("ArogyaUnicode-Bold", sys_arial))
            return "ArogyaUnicode", "ArogyaUnicode-Bold"
        except Exception as e:
            print(f"[ArogyaAI] Arial Unicode font registration error: {e}")

    return "Helvetica", "Helvetica-Bold"


FONT_REG, FONT_BOLD = register_fonts()


def generate_summary_pdf(data: Dict[str, Any]) -> bytes:
    """
    Generates a structured bilingual clinical summary PDF report.
    Puts primary emphasis on the Marathi Clinical Summary (मराठी वैद्यकीय सारांश),
    followed by bilingual structured clinical entities and English TextRank summary.
    Returns bytes of the generated PDF document.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    # Custom styles using Unicode Devanagari font
    title_style = ParagraphStyle(
        'DocTitle',
        fontName=FONT_BOLD,
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#0284c7'),
        spaceAfter=3
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        fontName=FONT_REG,
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#475569'),
        spaceAfter=8
    )

    section_heading = ParagraphStyle(
        'SectionHeading',
        fontName=FONT_BOLD,
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor('#0f766e'),
        spaceBefore=8,
        spaceAfter=4
    )

    body_style = ParagraphStyle(
        'BodyDark',
        fontName=FONT_REG,
        fontSize=9,
        leading=13.5,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=4
    )

    marathi_lead_style = ParagraphStyle(
        'MarathiLead',
        fontName=FONT_REG,
        fontSize=9.5,
        leading=14.5,
        textColor=colors.HexColor('#064e3b'),
        spaceAfter=4
    )

    disclaimer_style = ParagraphStyle(
        'DisclaimerText',
        fontName=FONT_REG,
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor('#92400e')
    )

    story = []

    # Title & Header
    story.append(Paragraph("ArogyaAI: Medical Report Summary | आरोग्य AI: वैद्यकीय तपासणी अहवाल", title_style))
    story.append(Paragraph("NLP-Powered English-to-Marathi Clinical Information Extraction, Summarization & Validation", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0284c7'), spaceAfter=8))

    # Academic Disclaimer Box
    disclaimer_html = (
        "<b>⚠️ शैक्षणिक व माहितीपर वैद्यकीय सूचना (Medical Disclaimer):</b> हा अहवाल NLP प्रणालीद्वारे स्वयंचलित "
        "तयार करण्यात आला आहे. हा अधिकृत वैद्यकीय सल्ला किंवा निदान नाही. कृपया प्रत्यक्ष उपचारांसाठी तज्ज्ञ डॉक्टरांचा सल्ला घ्यावा. "
        "<i>(Generated automatically by an academic NLP pipeline for educational and informational purposes.)</i>"
    )
    disclaimer_table = Table([[Paragraph(disclaimer_html, disclaimer_style)]], colWidths=[540])
    disclaimer_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fffbeb')),
        ('BORDER', (0, 0), (-1, -1), 1, colors.HexColor('#fde68a')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(disclaimer_table)
    story.append(Spacer(1, 8))

    # Patient Demographics
    entities = data.get("entities", {})
    p_info = entities.get("patient_info", {})
    if p_info:
        info_items = []
        if "name" in p_info:
            info_items.append(f"<b>नाव (Name):</b> {p_info['name']}")
        if "age" in p_info:
            info_items.append(f"<b>वय (Age):</b> {p_info['age']}")
        if "gender" in p_info:
            g_mr = "पुरुष (Male)" if p_info['gender'].lower() == "male" else ("स्त्री (Female)" if p_info['gender'].lower() == "female" else p_info['gender'])
            info_items.append(f"<b>लिंग (Gender):</b> {g_mr}")
        if "date" in p_info:
            info_items.append(f"<b>तारीख (Date):</b> {p_info['date']}")
            
        info_str = " &nbsp;&nbsp;|&nbsp;&nbsp; ".join(info_items)
        p_table = Table([[Paragraph(info_str, body_style)]], colWidths=[540])
        p_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('BORDER', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(p_table)
        story.append(Spacer(1, 8))

    # SECTION 1: PRIMARY FOCUS - MARATHI MEDICAL SUMMARY (मराठी वैद्यकीय सारांश)
    story.append(Paragraph("१. मराठी वैद्यकीय सारांश (Marathi Clinical Summary — मुख्य सारांश)", section_heading))
    
    marathi_text = data.get("marathi_summary", "मराठी सारांश उपलब्ध नाही.")
    marathi_clean = marathi_text.replace("\n\n", "<br/><br/>").replace("\n", "<br/>")
    
    # Check if structured Marathi report exists
    structured_mr = data.get("marathi_structured_summary", {})
    formatted_mr_text = structured_mr.get("formatted_report", "") if isinstance(structured_mr, dict) else ""
    
    if formatted_mr_text:
        # Display the formatted clinical breakdown in Marathi
        marathi_lead_html = formatted_mr_text.replace("\n\n", "<br/><br/>").replace("\n", "<br/>")
    else:
        marathi_lead_html = marathi_clean

    mr_box_table = Table([[Paragraph(marathi_lead_html, marathi_lead_style)]], colWidths=[540])
    mr_box_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0fdf4')),
        ('BORDER', (0, 0), (-1, -1), 1, colors.HexColor('#86efac')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(mr_box_table)
    story.append(Spacer(1, 8))

    # SECTION 2: STRUCTURED CLINICAL FINDINGS (तपशीलवार वैद्यकीय घटक)
    story.append(Paragraph("२. तपशीलवार वैद्यकीय माहिती (Structured Clinical Findings - Bilingual)", section_heading))

    findings_data = []
    diagnoses = ", ".join(entities.get("diagnoses", [])) or "None specifically noted"
    findings_data.append([Paragraph("<b>प्राथमिक निदान<br/>(Primary Diagnoses):</b>", body_style), Paragraph(diagnoses, body_style)])

    symptoms = ", ".join(entities.get("symptoms", [])) or "None explicitly noted"
    findings_data.append([Paragraph("<b>आढळलेली लक्षणे<br/>(Symptoms):</b>", body_style), Paragraph(symptoms, body_style)])

    meds = "<br/>".join([f"• {m}" for m in entities.get("medicines", [])]) or "None extracted"
    findings_data.append([Paragraph("<b>औषधोपचार व डोस<br/>(Prescribed Medications):</b>", body_style), Paragraph(meds, body_style)])

    tests = "<br/>".join([f"• {t}" for t in entities.get("tests", [])]) or "None noted"
    findings_data.append([Paragraph("<b>तपासण्या व निष्कर्ष<br/>(Key Investigations):</b>", body_style), Paragraph(tests, body_style)])

    recs = "<br/>".join([f"• {r}" for r in entities.get("recommendations", [])]) or "None noted"
    findings_data.append([Paragraph("<b>आहार व सल्ला<br/>(Diet & Advice):</b>", body_style), Paragraph(recs, body_style)])

    follow_ups = "<br/>".join([f"• {fu}" for fu in entities.get("follow_ups", [])]) or "None specified"
    findings_data.append([Paragraph("<b>पुढील तपासणी<br/>(Follow-up Instructions):</b>", body_style), Paragraph(follow_ups, body_style)])

    t_findings = Table(findings_data, colWidths=[140, 400])
    t_findings.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
    ]))
    story.append(t_findings)
    story.append(Spacer(1, 8))

    # SECTION 3: EXTRACTIVE ENGLISH SUMMARY (इंग्रजी वैद्यकीय सारांश)
    story.append(Paragraph("3. English Clinical Summary (TextRank NLP Reference)", section_heading))
    summary_text = data.get("english_summary", "No summary available.")
    summary_html = summary_text.replace("\n\n", "<br/><br/>").replace("\n", "<br/>")
    story.append(Paragraph(summary_html, body_style))
    story.append(Spacer(1, 8))

    # SECTION 4: CLINICAL ENTITY VALIDATION (वैद्यकीय घटक पडताळणी अहवाल)
    val = data.get("validation", {})
    warnings = val.get("warnings", [])
    story.append(Paragraph("४. वैद्यकीय घटक पडताळणी अहवाल (Clinical Validation Checkpoint)", section_heading))
    if not warnings:
        val_p = Paragraph("<font color='#166534'><b>[PASSED]</b> मूळ अहवालातील सर्व औषधे, डोस (Dosages) व संख्यात्मक निर्देशक इंग्रजी सारांश व मराठी अनुवादात सुरक्षित राखले गेले आहेत.</font>", body_style)
    else:
        val_lines = "<br/>".join([f"• <font color='#92400e'>[ALERT]</font> {w}" for w in warnings])
        val_p = Paragraph(val_lines, body_style)
    story.append(val_p)

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
