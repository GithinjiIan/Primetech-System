# students/cert_utils.py
import qrcode
from io import BytesIO
from fpdf import FPDF
from django.contrib.staticfiles import finders
import os

# Brand palette — kept in sync with static/css/custom.css
NAVY = (15, 23, 42)        # --brand-navy #0f172a
NAVY_DEEP = (2, 6, 23)     # --brand-dark  #020617
ACCENT = (14, 165, 233)    # --brand-accent #0ea5e9
ORANGE = (247, 148, 29)    # --brand-orange #f7941d
GRAY = (203, 213, 225)     # --brand-gray  #cbd5e1
MUTED = (85, 85, 85)


def generate_certificate_pdf(student_name, course_name, completion_date,
                              certificate_id, verify_url, director_name="Ian Githinji",
                              director_title="Academic Director"):
    """
    Returns PDF bytes. Call this from any view, command, or signal.
    Looks for a logo at static/img/certificate-logo.png (falls back to a
    'PT' badge if none is found) and a signature at static/img/signature.png.
    """
    # QR Code
    qr_data = f"""CERTIFICATE OF COMPLETION
Student: {student_name}
Course: {course_name}
Issued: {completion_date}
ID: {certificate_id}
Verify: {verify_url}"""

    qr = qrcode.make(qr_data.strip())
    qr_buf = BytesIO()
    qr.save(qr_buf, format='PNG')
    qr_buf.seek(0)

    # PDF
    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.set_auto_page_break(False)
    pdf.add_page()

    w, h = 297, 210

    # --- Background watermark wordmark (faint, diagonal) ---
    try:
        with pdf.rotation(20, x=w / 2, y=h / 2):
            pdf.set_font('Helvetica', 'B', 130)
            pdf.set_text_color(15, 23, 42)
            with pdf.local_context(fill_opacity=0.035, stroke_opacity=0.035):
                pdf.set_xy(-40, h / 2 - 30)
                pdf.cell(w + 80, 60, 'PRIMETECH', align='C')
    except AttributeError:
        # Older fpdf builds without rotation/local_context support — skip watermark gracefully
        pass

    # --- Outer / inner frame ---
    pdf.set_draw_color(*NAVY)
    pdf.set_line_width(0.9)
    pdf.rect(14, 14, w - 28, h - 28, style='D')

    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(0.35)
    pdf.rect(21, 21, w - 42, h - 42, style='D')

    # --- Corner accent brackets (orange), echoing the HTML template ---
    pdf.set_draw_color(*ORANGE)
    pdf.set_line_width(1.4)
    bracket = 26
    # top-left
    pdf.line(14, 14 + bracket, 14, 14)
    pdf.line(14, 14, 14 + bracket, 14)
    # bottom-right
    pdf.line(w - 14, h - 14 - bracket, w - 14, h - 14)
    pdf.line(w - 14 - bracket, h - 14, w - 14, h - 14)

    # --- Logo + brand header ---
    logo_path = finders.find('img/logo New.png') or finders.find('img/logo.png')
    logo_size = 16
    logo_x = w / 2 - logo_size / 2
    logo_y = 26
    if logo_path and os.path.exists(logo_path):
        pdf.image(logo_path, x=logo_x, y=logo_y, w=logo_size, h=logo_size)
    else:
        # Fallback badge: rounded navy square with "PT" initials
        pdf.set_fill_color(*NAVY)
        pdf.rect(logo_x, logo_y, logo_size, logo_size, style='F')
        pdf.set_font('Helvetica', 'B', 13)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(logo_x, logo_y + 4.5)
        pdf.cell(logo_size, 7, 'PT', align='C')

    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_xy(0, logo_y + logo_size + 3)
    pdf.set_text_color(*NAVY)
    pdf.cell(w / 2 - 2, 6, 'PRIMETECH', align='R')
    pdf.set_text_color(*ORANGE)
    pdf.set_xy(w / 2 + 2, logo_y + logo_size + 3)
    pdf.cell(w / 2 - 2, 6, 'FOUNDATION', align='L')

    # --- Heading ---
    pdf.set_font('Helvetica', 'B', 36)
    pdf.set_text_color(*NAVY)
    pdf.set_y(66)
    pdf.cell(w, 14, 'Certificate of Completion', align='C')

    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*GRAY)
    pdf.set_y(81)
    pdf.cell(w, 6, 'A W A R D E D   F O R   O U T S T A N D I N G   A C H I E V E M E N T', align='C')

    pdf.set_font('Helvetica', '', 11)
    pdf.set_text_color(*MUTED)
    pdf.set_y(95)
    pdf.cell(w, 7, 'This is to certify that', align='C')

    # --- Student name + accent underline ---
    pdf.set_font('Helvetica', 'B', 26)
    pdf.set_text_color(*NAVY)
    pdf.set_y(105)
    pdf.cell(w, 13, student_name, align='C')

    name_width = pdf.get_string_width(student_name) + 10
    line_y = 120
    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(1.1)
    pdf.line(w / 2 - name_width / 2, line_y, w / 2, line_y)
    pdf.set_draw_color(*ORANGE)
    pdf.line(w / 2, line_y, w / 2 + name_width / 2, line_y)

    pdf.set_font('Helvetica', '', 11)
    pdf.set_text_color(*MUTED)
    pdf.set_y(126)
    pdf.cell(w, 7, 'has successfully completed the course', align='C')

    pdf.set_font('Helvetica', 'B', 18)
    pdf.set_text_color(*ACCENT)
    pdf.set_y(136)
    pdf.cell(w, 10, course_name, align='C')

    pdf.set_font('Helvetica', '', 11)
    pdf.set_text_color(*MUTED)
    pdf.set_y(150)
    pdf.cell(w, 7, f'Issued on {completion_date}', align='C')

    # --- QR block ---
    qr_x, qr_y, qr_size = 28, h - 52, 24
    pdf.set_draw_color(*GRAY)
    pdf.set_line_width(0.3)
    pdf.rect(qr_x - 2, qr_y - 2, qr_size + 4, qr_size + 4, style='D')
    pdf.image(qr_buf, x=qr_x, y=qr_y, w=qr_size, h=qr_size)
    pdf.set_font('Helvetica', 'B', 7.5)
    pdf.set_text_color(120, 120, 120)
    pdf.set_xy(qr_x - 2, h - 25)
    pdf.cell(qr_size + 4, 5, 'SCAN TO VERIFY', align='C')

    # --- Signature block ---
    sig_path = finders.find('img/signature.png') or finders.find('images/director-signature.png')
    if sig_path and os.path.exists(sig_path):
        pdf.image(sig_path, x=w - 78, y=h - 58, w=42, h=18)

    pdf.set_draw_color(*NAVY)
    pdf.set_line_width(0.4)
    pdf.line(w - 80, h - 37, w - 30, h - 37)

    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_text_color(*NAVY)
    pdf.set_xy(w - 80, h - 34)
    pdf.cell(50, 6, director_name, align='C')

    pdf.set_font('Helvetica', '', 8.5)
    pdf.set_text_color(*MUTED)
    pdf.set_xy(w - 80, h - 28)
    pdf.cell(50, 5, director_title.upper(), align='C')

    # --- Certificate ID chip (reversed-out pill, like the HTML badge) ---
    chip_text = f'CERTIFICATE ID: {str(certificate_id).upper()}'
    pdf.set_font('Courier', 'B', 8)
    chip_w = pdf.get_string_width(chip_text) + 12
    chip_x = w / 2 - chip_w / 2
    chip_y = h - 21
    pdf.set_fill_color(*NAVY)
    pdf.rect(chip_x, chip_y, chip_w, 7, style='F', round_corners=True, corner_radius=3.5)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(chip_x, chip_y + 1.2)
    pdf.cell(chip_w, 5, chip_text, align='C')

    pdf_data = pdf.output(dest='S')
    if isinstance(pdf_data, bytearray):
        return bytes(pdf_data)
    if isinstance(pdf_data, str):
        return pdf_data.encode('latin-1')
    return pdf_data