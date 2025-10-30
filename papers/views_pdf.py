
from django.http import HttpResponse
from .models import QuestionPaper
from django.shortcuts import get_object_or_404
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from io import BytesIO
import re


def _wrap_text(text, font_name, font_size, max_width):
    """Simple word-wrap: returns list of lines that fit within max_width."""
    words = text.split()
    if not words:
        return ['']
    lines = []
    current = words[0]
    for w in words[1:]:
        test = current + ' ' + w
        width = pdfmetrics.stringWidth(test, font_name, font_size)
        if width <= max_width:
            current = test
        else:
            lines.append(current)
            current = w
    lines.append(current)
    return lines


def _parse_metadata_and_body(content):
    """Parse leading metadata lines of the form 'Key: value' from content.

    Returns (metadata_dict, body_text)
    """
    meta = {}
    lines = content.splitlines()
    body_start = 0
    for i, line in enumerate(lines[:20]):  # only inspect first 20 lines for metadata
        if not line.strip():
            # empty line may separate metadata from body
            body_start = i + 1
            break
        if ':' in line:
            parts = line.split(':', 1)
            key = parts[0].strip().lower()
            value = parts[1].strip()
            meta[key] = value
            body_start = i + 1
        else:
            # if a line does not match key:value, assume metadata section ended
            body_start = i
            break

    body = '\n'.join(lines[body_start:]).strip()
    return meta, body


def download_pdf(request, pk):
    paper = get_object_or_404(QuestionPaper, pk=pk)
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Parse metadata if available in the content
    meta, body = _parse_metadata_and_body(paper.content or '')

    college = meta.get('college', meta.get('institution', ''))
    exam = meta.get('exam', meta.get('title', 'Question Paper'))
    subject = meta.get('subject', '')
    marks = meta.get('marks', meta.get('total marks', ''))
    duration = meta.get('time', meta.get('duration', ''))

    # Header
    y = height - 50
    p.setFont("Helvetica-Bold", 18)
    header_title = college if college else 'Question Paper'
    p.drawCentredString(width / 2, y, header_title)
    y -= 26

    p.setFont("Helvetica-Bold", 14)
    p.drawCentredString(width / 2, y, exam or 'Question Paper')
    y -= 22

    # subject on left, marks/time on right
    p.setFont("Helvetica", 11)
    left_text = f"Subject: {subject}" if subject else ''
    right_parts = []
    if marks:
        right_parts.append(f"Marks: {marks}")
    if duration:
        right_parts.append(f"Time: {duration}")
    right_text = '   '.join(right_parts)

    if left_text:
        p.drawString(60, y, left_text)
    if right_text:
        p.drawRightString(width - 60, y, right_text)
    y -= 18

    # horizontal separator
    p.setLineWidth(0.5)
    p.line(50, y, width - 50, y)
    y -= 18

    # Body: prepare and sanitize text to fit page width
    p.setFont("Helvetica", 11)
    left_margin = 60
    right_margin = 60
    max_text_width = width - left_margin - right_margin
    if not body:
        body = paper.content or ''

    # Remove a possible generator summary line at the top (e.g., "Here are 5 bunches...")
    def _is_summary_line(line):
        l = line.strip().lower()
        if not l:
            return False
        # common summary starters
        if l.startswith('here are') or l.startswith('here is') or l.startswith('generated') or l.startswith('summary') or l.startswith('note'):
            return True
        # lines that explicitly mention bunches and questions (likely a generator summary)
        if 'bunch' in l and 'question' in l:
            return True
        if 'bunches' in l and 'questions' in l:
            return True
        return False

    lines = body.splitlines()
    # drop up to first 6 lines if they look like a summary
    drop_idx = 0
    for i in range(min(6, len(lines))):
        if _is_summary_line(lines[i]):
            drop_idx = i + 1
            continue
        # if the line is short and contains counts like '5 bunches' also drop
        low = lines[i].strip().lower()
        if re.search(r'\b\d+\s+bunch', low) and re.search(r'\d+\s+question', low):
            drop_idx = i + 1
            continue
        break
    if drop_idx > 0:
        body = '\n'.join(lines[drop_idx:]).lstrip()

    # Strip markdown symbols that may have been left (#, *, `)
    body = re.sub(r"[#*`]+", '', body)
    # Remove lines that are separators like '--' or '----'
    body = re.sub(r'(?m)^[\s-]{2,}$\n?', '', body)
    # Remove any explicit 'Total Marks' lines produced by the generator in the body
    body = re.sub(r'(?mi)^[ \t]*total\s*marks\s*[:\-\s]*\d*.*$\n?', '', body)

    # Page numbering
    page_num = 1

    # Helper to start a new page when needed and draw minimal header and footer
    def _draw_footer(page_no):
        footer_text = f"Page {page_no}"
        p.setFont("Helvetica", 9)
        p.drawCentredString(width / 2, 30, footer_text)

    def _ensure_space(required_height):
        nonlocal y, page_num
        if y - required_height < 72:
            # draw footer for current page
            _draw_footer(page_num)
            p.showPage()
            page_num += 1
            y = height - 50
            # small header on new page
            p.setFont("Helvetica-Bold", 12)
            p.drawCentredString(width / 2, y, header_title)
            y -= 20
            p.setFont("Helvetica", 11)

    # Render paragraphs with detection for section headers and numbered questions
    paragraphs = body.split('\n\n') if body else []
    for para in paragraphs:
        para = para.strip()
        if not para:
            y -= 12
            continue

        # Detect section/bunch header (e.g., 'Bunch 1', 'Bunch A', 'Section A', 'Part I')
        first_line = para.splitlines()[0].strip()
        if re.match(r'^(bunch|section|part|group)\b', first_line, re.I) or re.match(r'^[A-Z0-9]+\s*[:\-]\s*$', first_line):
            # Render as section header
            _ensure_space(28)
            p.setFont("Helvetica-Bold", 13)
            p.drawString(left_margin, y, first_line)
            y -= 18
            p.setFont("Helvetica", 11)
            # if there is more content after the first line, render it below
            rest = '\n'.join(para.splitlines()[1:]).strip()
            if rest:
                wrapped = _wrap_text(rest, "Helvetica", 11, max_text_width)
                for line in wrapped:
                    _ensure_space(16)
                    p.drawString(left_margin, y, line)
                    y -= 16
            y -= 8
            continue

        # Detect numbered question at start (e.g., '1. ...' or '1) ...')
        m = re.match(r'^\s*(\d+[\.)])\s*(.*)', para, re.S)
        if m:
            qnum = m.group(1)
            qrest = m.group(2).replace('\n', ' ').strip()
            indent = left_margin + 16
            num_width = pdfmetrics.stringWidth(qnum + ' ', "Helvetica", 11)
            wrap_width = max_text_width - (indent - left_margin)
            wrapped = _wrap_text(qrest, "Helvetica", 11, wrap_width)
            _ensure_space(16 * (len(wrapped) + 1))
            # draw question number
            p.setFont("Helvetica-Bold", 11)
            p.drawString(left_margin, y, qnum)
            p.setFont("Helvetica", 11)
            # draw first line of content next to number
            if wrapped:
                p.drawString(left_margin + num_width + 6, y, wrapped[0])
                y -= 16
                for cont_line in wrapped[1:]:
                    _ensure_space(16)
                    p.drawString(indent, y, cont_line)
                    y -= 16
            else:
                y -= 16
            y -= 6
            continue

        # Fallback: regular paragraph
        wrapped = _wrap_text(para.replace('\n', ' '), "Helvetica", 11, max_text_width)
        _ensure_space(16 * (len(wrapped) + 1))
        for line in wrapped:
            p.drawString(left_margin, y, line)
            y -= 16
        y -= 8

    # Page numbering handled during page breaks; we intentionally do not print a 'Total Marks' footer here

    p.showPage()
    p.save()
    buffer.seek(0)
    filename = f"question_paper_{pk}.pdf"
    if subject:
        safe_subj = ''.join(c for c in subject if c.isalnum() or c in (' ', '-', '_')).strip().replace(' ', '_')
        filename = f"question_paper_{safe_subj}_{pk}.pdf"
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
