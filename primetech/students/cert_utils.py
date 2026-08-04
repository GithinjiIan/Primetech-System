# students/cert_utils.py
import qrcode
import base64
from io import BytesIO
from fpdf import FPDF
from django.contrib.staticfiles import finders
from django.conf import settings
import os


def generate_certificate_pdf(student_name, course_name, completion_date, 
                             certificate_id, verify_url, director_name="Dr. Jane Smith",
                             director_title="Academic Director"):
    """
    Returns PDF bytes. Call this from any view, command, or signal.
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
    navy = (26, 54, 93)
    gold = (201, 162, 39)
    
    # Borders
    pdf.set_draw_color(*navy)
    pdf.set_line_width(1.2)
    pdf.rect(15, 15, w-30, h-30, style='D')
    
    pdf.set_draw_color(*gold)
    pdf.set_line_width(0.4)
    pdf.rect(22, 22, w-44, h-44, style='D')
    
    # Content
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(*navy)
    pdf.set_y(35)
    pdf.cell(w, 8, 'PRIMETECH LMS', align='C')
    
    pdf.set_font('Helvetica', 'B', 42)
    pdf.set_y(52)
    pdf.cell(w, 16, 'Certificate', align='C')
    
    pdf.set_font('Helvetica', '', 14)
    pdf.set_text_color(85, 85, 85)
    pdf.set_y(70)
    pdf.cell(w, 8, 'of Completion', align='C')
    
    pdf.set_font('Helvetica', '', 12)
    pdf.set_y(88)
    pdf.cell(w, 8, 'This is to certify that', align='C')
    
    pdf.set_font('Helvetica', 'B', 28)
    pdf.set_text_color(*gold)
    pdf.set_y(100)
    pdf.cell(w, 14, student_name, align='C')
    
    pdf.set_font('Helvetica', '', 12)
    pdf.set_text_color(85, 85, 85)
    pdf.set_y(120)
    pdf.cell(w, 8, 'has successfully completed', align='C')
    
    pdf.set_font('Helvetica', 'B', 20)
    pdf.set_text_color(*navy)
    pdf.set_y(130)
    pdf.cell(w, 12, course_name, align='C')
    
    pdf.set_font('Helvetica', '', 12)
    pdf.set_y(146)
    pdf.cell(w, 8, completion_date, align='C')
    
    # QR
    pdf.image(qr_buf, x=30, y=h-55, w=25, h=25)
    pdf.set_font('Helvetica', '', 8)
    pdf.set_text_color(100, 100, 100)
    pdf.set_xy(30, h-28)
    pdf.cell(25, 5, 'Scan to Verify', align='C')
    
    # Signature
    sig_path = finders.find('images/director-signature.png')
    if sig_path and os.path.exists(sig_path):
        pdf.image(sig_path, x=w-75, y=h-60, w=45, h=20)
    
    pdf.set_draw_color(50, 50, 50)
    pdf.set_line_width(0.3)
    pdf.line(w-80, h-38, w-30, h-38)
    
    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_text_color(*navy)
    pdf.set_xy(w-80, h-35)
    pdf.cell(50, 6, director_name, align='C')
    
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(85, 85, 85)
    pdf.set_xy(w-80, h-29)
    pdf.cell(50, 5, director_title, align='C')
    
    pdf.set_font('Courier', '', 8)
    pdf.set_text_color(150, 150, 150)
    pdf.set_y(h-22)
    pdf.cell(w, 5, f'Certificate ID: {str(certificate_id).upper()}', align='C')
    
    return pdf.output(dest='S').encode('latin-1')