import json
import logging
import os
import re
from django.conf import settings
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
import google.generativeai as genai
from .models import QuestionPaper, TeacherReminder
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponseForbidden
from django.http import FileResponse, HttpResponse
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_LEFT, TA_CENTER

logger = logging.getLogger(__name__)

# Configure the Gemini API
client = genai.configure(api_key=settings.GEMINI_API_KEY)

def landing(request):
    """Landing page - redirect based on user role"""
    if request.user.is_authenticated:
        # Redirect admins to admin dashboard, teachers to generation page
        if request.user.is_staff:
            return redirect('admin_dashboard')
        return redirect('home')
    return render(request, "papers/landing.html")

@login_required(login_url='/login/')
def home(request):
    # Check if user is banned
    try:
        if hasattr(request.user, 'profile') and request.user.profile.banned:
            from django.contrib.auth import logout
            logout(request)
            from django.contrib import messages
            messages.error(request, 'Your account has been banned. Please contact the administrator.')
            return redirect('login')
    except Exception:
        pass
    
    # Get only non-expired active reminders for the current user
    from django.utils import timezone
    from datetime import datetime
    
    all_reminders = TeacherReminder.objects.filter(
        teacher=request.user, 
        is_dismissed=False
    )
    
    # Filter out expired reminders (past event time)
    active_reminders = []
    now = timezone.now()
    
    for reminder in all_reminders:
        event_datetime = datetime.combine(reminder.event_date, reminder.event_time)
        if not timezone.is_aware(event_datetime):
            event_datetime = timezone.make_aware(event_datetime)
        
        # Only show if event hasn't passed yet
        if event_datetime >= now:
            active_reminders.append(reminder)
    
    # Sort by date and time
    active_reminders.sort(key=lambda r: (r.event_date, r.event_time))
    
    context = {
        'user_reminders': active_reminders
    }
    return render(request, "papers/home.html", context)


@require_POST
@login_required(login_url='/login/')
def generate_paper(request):
    """
    Accepts JSON { "prompt": "..." } and returns { "content": "..." }
    """
    try:
        data = json.loads(request.body.decode("utf-8"))
        # Accept either a raw prompt or structured fields from the client
        raw_prompt = (data.get("prompt") or "").strip()
        course_outcome = (data.get("courseOutcome") or "").strip()
        # Structured fields (client uses these)
        num_bunches = data.get('numBunches') or data.get('num_bunches')
        questions_per_bunch = data.get('questionsPerBunch') or data.get('questions_per_bunch')
        marks_per_question = data.get('marksPerQuestion') or data.get('marks_per_question')
        hardness = data.get('hardness') or data.get('level')
        extra = (data.get('extra') or data.get('promptExtra') or '').strip()

        if not raw_prompt and not (num_bunches and questions_per_bunch):
            return JsonResponse({"error": "Prompt or structured parameters (numBunches and questionsPerBunch) are required"}, status=400)

        # Prevent banned users from generating
        try:
            if hasattr(request.user, 'profile') and request.user.profile.banned:
                return JsonResponse({"error": "Your account has been banned from generating papers."}, status=403)
        except Exception:
            # ignore profile lookup errors
            pass

        # Build a strict prompt that instructs the generator how to format output
        if num_bunches and questions_per_bunch:
            try:
                nb = int(num_bunches)
                qp = int(questions_per_bunch)
            except Exception:
                return JsonResponse({"error": "numBunches and questionsPerBunch must be integers"}, status=400)

            prompt_lines = []
            prompt_lines.append("You are an exam paper generator. Follow these instructions exactly:")
            
            # Add course outcome if provided
            if course_outcome:
                prompt_lines.append(f"Course Learning Outcomes (CLOs): {course_outcome}")
                prompt_lines.append("Generate questions that directly assess and map to these course outcomes. Each question should test the specific knowledge or skills defined in the outcomes.")
            
            prompt_lines.append(f"Generate {nb} separate groups (bunches). Label them 'Bunch 1', 'Bunch 2', ... up to {nb}.")
            prompt_lines.append(f"For each bunch, provide exactly {qp} questions. Number questions 1..{qp} within each bunch.")
            if marks_per_question:
                prompt_lines.append(f"Each question should indicate marks as '({marks_per_question} marks)' immediately after the question.")
            prompt_lines.append("Do not use markdown, headings, code blocks, or bullet list characters. Return plain text only.")
            if hardness:
                prompt_lines.append(f"Use an overall difficulty setting: {hardness}. Adjust question complexity accordingly.")
            if extra:
                prompt_lines.append(f"Additional instructions: {extra}")
            prompt_lines.append("At the end of each bunch, indicate 'Total marks for Bunch X: <sum>'. At the end of the paper, indicate 'Total Marks: <sum>'.")
            prompt_lines.append("Make questions clear, unambiguous, and suitable for a formal written exam. Avoid filler text or meta commentary.")
            # If teacher provided a raw prompt (extra details or subject), append it
            if raw_prompt:
                prompt_lines.append("Context/subject details: " + raw_prompt)

            prompt = "\n".join(prompt_lines)
        else:
            # For raw prompt mode, prepend course outcome context if provided
            prompt_parts = []
            if course_outcome:
                prompt_parts.append(f"Course Learning Outcomes to assess: {course_outcome}")
                prompt_parts.append("Generate questions that test these specific outcomes.")
            prompt_parts.append(raw_prompt)
            prompt = "\n".join(prompt_parts)

        if not settings.GEMINI_API_KEY:
            return JsonResponse({"error": "Server missing GEMINI_API_KEY"}, status=500)

        # Call Gemini
        try:
            logger.info(f"Generating question with prompt: {prompt}")
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            try:
                response = model.generate_content(prompt)
                logger.info(f"Gemini API raw response: {response}")
                generated_text = getattr(response, 'text', None)
                if not generated_text:
                    logger.error(f"No text returned from Gemini API. Response: {response}")
                    return JsonResponse({
                        "error": "No content generated by Gemini API.",
                        "details": "The API response was empty. Please try again."
                    }, status=500)
            except google.api_core.exceptions.ServiceUnavailable as service_exc:
                logger.error(f"Gemini API service unavailable: {service_exc}")
                return JsonResponse({
                    "error": "Service temporarily unavailable",
                    "details": "Unable to connect to the AI service. Please check your internet connection and try again in a few minutes."
                }, status=503)
            except google.api_core.exceptions.RetryError as retry_exc:
                logger.error(f"Gemini API retry error: {retry_exc}")
                return JsonResponse({
                    "error": "Connection timeout",
                    "details": "The request timed out. Please check your internet connection and try again."
                }, status=504)
        except Exception as api_exc:
            logger.exception("Gemini API error")
            return JsonResponse({
                "error": "Gemini API error",
                "details": str(api_exc)
            }, status=500)

        return JsonResponse({"content": generated_text})
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        logger.exception("Error in generate_paper")
        return JsonResponse({"error": str(e)}, status=500)


def review(request):
    # POST: show generated content not saved yet
    if request.method == "POST":
        content = request.POST.get("content", "")
        # parse metadata from content if present to pre-fill fields
        meta = {}
        lines = content.splitlines()
        body_start = 0
        for i, line in enumerate(lines[:20]):
            if not line.strip():
                body_start = i + 1
                break
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip().lower()] = v.strip()
                body_start = i + 1
            else:
                body_start = i
                break
        body = '\n'.join(lines[body_start:]).strip()
        return render(request, "papers/review.html", {"content": body, "meta": meta})
    # GET with id: show saved paper
    pk = request.GET.get("id")
    if pk:
        paper = get_object_or_404(QuestionPaper, pk=pk)
        # parse saved metadata
        content = paper.content or ''
        meta = {}
        lines = content.splitlines()
        body_start = 0
        for i, line in enumerate(lines[:20]):
            if not line.strip():
                body_start = i + 1
                break
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip().lower()] = v.strip()
                body_start = i + 1
            else:
                body_start = i
                break
        body = '\n'.join(lines[body_start:]).strip()
        return render(request, "papers/review.html", {"content": body, "paper": paper, "meta": meta})
    return redirect("home")


def edit(request):
    if request.method == "POST":
        content = request.POST.get("content", "")
        pk = request.POST.get("id")
        return render(request, "papers/edit.html", {"content": content, "id": pk})
    return redirect("home")



@require_POST
@login_required(login_url='/login/')
def save_paper(request):
    content = (request.POST.get("content") or "").strip()
    if not content:
        return HttpResponseBadRequest("No content provided")

    # Optional metadata fields
    college = (request.POST.get('college') or '').strip()
    exam = (request.POST.get('exam') or '').strip()
    subject = (request.POST.get('subject') or '').strip()
    duration = (request.POST.get('time') or '').strip()
    
    # Extract total marks from the generated content
    marks = ''
    # Look for "Total Marks: <number>" pattern in the content
    total_marks_match = re.search(r'Total\s+Marks?\s*[:\-]?\s*(\d+)', content, re.IGNORECASE)
    if total_marks_match:
        marks = total_marks_match.group(1)

    # Prepend metadata if provided
    meta_lines = []
    if college:
        meta_lines.append(f"College: {college}")
    if exam:
        meta_lines.append(f"Exam: {exam}")
    if subject:
        meta_lines.append(f"Subject: {subject}")
    if marks:
        meta_lines.append(f"Marks: {marks}")
    if duration:
        meta_lines.append(f"Time: {duration}")

    combined_content = ''
    if meta_lines:
        combined_content = '\n'.join(meta_lines) + '\n\n' + content
    else:
        combined_content = content

    pk = request.POST.get("id")
    if pk:
        paper = get_object_or_404(QuestionPaper, pk=pk)
        # Only allow editing if the user owns the paper
        if paper.user != request.user:
            return HttpResponseBadRequest("Not allowed")
        paper.content = combined_content
        paper.save()
    else:
        paper = QuestionPaper.objects.create(content=combined_content, user=request.user)
    return redirect(f"/review/?id={paper.pk}")


@login_required(login_url='/login/')
def my_papers(request):
    papers = QuestionPaper.objects.filter(user=request.user).order_by('-created_at')
    return render(request, "papers/my_papers.html", {"papers": papers})


def view_paper(request, pk):
    paper = get_object_or_404(QuestionPaper, pk=pk)
    return render(request, "papers/review.html", {"content": paper.content, "paper": paper})


@login_required(login_url='/login/')
def ppt_generator(request):
    return render(request, 'papers/ppt.html')


@require_POST
@login_required(login_url='/login/')
def generate_ppt(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
        prompt = (data.get('prompt') or '').strip()
        if not prompt:
            return JsonResponse({'error': 'Prompt is required'}, status=400)

        # Basic ban check
        try:
            if hasattr(request.user, 'profile') and request.user.profile.banned:
                return JsonResponse({"error": "Your account has been banned from generating content."}, status=403)
        except Exception:
            pass

        # Build a PPT-specific prompt template
        prompt_text = 'You are a slide deck generator. Create a list of slides.' + '\n' + prompt
        if not settings.GEMINI_API_KEY:
            return JsonResponse({'error': 'Server missing GEMINI_API_KEY'}, status=500)

        try:
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt_text)
            generated_text = getattr(response, 'text', None)
            if not generated_text:
                return JsonResponse({'error': 'No content generated'}, status=500)
        except Exception as e:
            logger.exception('Error calling generator for PPTX')
            return JsonResponse({'error': 'Generator error: ' + str(e)}, status=500)

        return JsonResponse({'content': generated_text})
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)


@require_POST
@login_required(login_url='/login/')
def generate_pptx_download(request):
    """Generate a PPTX from a prompt and return it as a downloadable file."""
    try:
        data = json.loads(request.body.decode('utf-8'))
        prompt = (data.get('prompt') or '').strip()
        if not prompt:
            return JsonResponse({'error': 'Prompt is required'}, status=400)

        # Ban check
        try:
            if hasattr(request.user, 'profile') and request.user.profile.banned:
                return JsonResponse({"error": "Your account has been banned from generating content."}, status=403)
        except Exception:
            pass

        # Reuse generator logic
        prompt_text = 'You are a slide deck generator. Create a list of slides.' + '\n' + prompt
        if not settings.GEMINI_API_KEY:
            return JsonResponse({'error': 'Server missing GEMINI_API_KEY'}, status=500)

        try:
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt_text)
            generated_text = getattr(response, 'text', None)
            if not generated_text:
                return JsonResponse({'error': 'No content generated'}, status=500)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

        # Build PPTX
        try:
            prs_bytes = _build_pptx_from_text(generated_text)
            filename = 'slides.pptx'
            return FileResponse(prs_bytes, as_attachment=True, filename=filename)
        except RuntimeError as re:
            # Likely python-pptx not installed; return friendly JSON error
            logger.exception('PPTX build error (missing dependency)')
            return JsonResponse({'error': str(re)}, status=500)
        except Exception as e:
            logger.exception('Unexpected error building PPTX')
            return JsonResponse({'error': 'Error generating PPTX: ' + str(e)}, status=500)

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)


def _build_pptx_from_text(text):
    """Convert generator plain text into a PPTX and return BytesIO positioned at start."""
    # Import python-pptx lazily so Django can start even when the package is not installed.
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
    except ImportError:
        raise RuntimeError("python-pptx is not installed")
    # Sanitize common markdown characters and split into slide blocks.
    # Remove inline backticks and stray '#' characters and trim.
    raw = text.replace('`', '')
    # We'll keep '*' for line-start bullets detection but remove inline '*' later.
    # Split into parts by double newlines; fallback to single lines if needed.
    parts = [p.strip() for p in raw.split('\n\n') if p.strip()]
    if not parts:
        parts = [l.strip() for l in raw.splitlines() if l.strip()]

    slides = []
    for p in parts:
        # Normalize lines in the block and sanitize leading markdown chars
        lines = []
        for ln in p.splitlines():
            s = ln.strip()
            if not s:
                continue
            # Remove leading hash marks used as headings: '# Title' -> 'Title'
            while s.startswith('#'):
                s = s[1:].strip()
            # Remove inline asterisks used for emphasis, but preserve leading '-' or '*' for bullets
            if s.startswith('- ') or s.startswith('* ') or s[0:2].isdigit() and s[2:3] == '.':
                # keep bullet marker at start for now
                pass
            else:
                s = s.replace('*', '')
            # remove any remaining backticks
            s = s.replace('`', '')
            lines.append(s)
        if not lines:
            continue
        title = lines[0]
        body = '\n'.join(lines[1:]) if len(lines) > 1 else ''
        slides.append({'title': title, 'body': body})

    prs = Presentation()
    # Choose a blank slide layout (usually index 5 or 6 depending on template). Use title + content if available.
    title_layout = prs.slide_layouts[1] if len(prs.slide_layouts) > 1 else prs.slide_layouts[0]
    from pptx.enum.text import PP_ALIGN

    for s in slides:
        slide = prs.slides.add_slide(title_layout)
        # sanitize title
        title_text = (s.get('title') or '').strip()
        if title_text:
            try:
                if slide.shapes.title:
                    tframe = slide.shapes.title.text_frame
                    tframe.clear()
                    tframe.text = title_text
                    # center title
                    for p in tframe.paragraphs:
                        p.alignment = PP_ALIGN.CENTER
                        if p.runs:
                            for r in p.runs:
                                r.font.size = Pt(28)
                else:
                    # add a textbox for title
                    tbox = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(9), Inches(1))
                    tf = tbox.text_frame
                    tf.text = title_text
                    for p in tf.paragraphs:
                        p.alignment = PP_ALIGN.CENTER
            except Exception:
                # fallback: ignore title
                pass
        # add body if present
        if s['body']:
            body_lines = [ln for ln in s['body'].split('\n') if ln.strip()]
            try:
                # Try to use placeholder for content if available
                if len(slide.shapes.placeholders) > 1:
                    body_shape = slide.shapes.placeholders[1]
                    tf = body_shape.text_frame
                    tf.clear()
                    tf.word_wrap = True
                    for i, ln in enumerate(body_lines):
                        raw_ln = ln.strip()
                        # detect bullet markers
                        is_bullet = False
                        text = raw_ln
                        if raw_ln.startswith('- ') or raw_ln.startswith('* '):
                            is_bullet = True
                            text = raw_ln[2:].strip()
                        else:
                            # numbered list like '1. Item'
                            import re
                            m = re.match(r"^\d+\.\s+(.*)$", raw_ln)
                            if m:
                                is_bullet = True
                                text = m.group(1).strip()
                        # remove stray '*' and '#' inside text
                        text = text.replace('*', '').replace('#', '')

                        if i == 0:
                            p = tf.paragraphs[0]
                            p.text = text
                            p.font.size = Pt(20)
                            p.alignment = PP_ALIGN.LEFT
                            if is_bullet:
                                p.level = 0
                                p.font.size = Pt(18)
                        else:
                            p = tf.add_paragraph()
                            p.text = text
                            p.font.size = Pt(18)
                            p.alignment = PP_ALIGN.LEFT
                            if is_bullet:
                                p.level = 0
                                p.font.size = Pt(18)
                else:
                    # last-resort: textbox
                    left = Inches(1)
                    top = Inches(1.8)
                    width = Inches(8)
                    height = Inches(4.5)
                    txBox = slide.shapes.add_textbox(left, top, width, height)
                    tf = txBox.text_frame
                    tf.clear()
                    for ln in body_lines:
                        txt = ln.replace('*', '').replace('#', '')
                        p = tf.add_paragraph() if tf.paragraphs else tf.paragraphs[0]
                        p.text = txt
                        p.font.size = Pt(18)
                        p.alignment = PP_ALIGN.LEFT
            except Exception:
                # If anything goes wrong with formatting, fall back to simple textbox
                try:
                    left = Inches(1)
                    top = Inches(1.8)
                    width = Inches(8)
                    height = Inches(4.5)
                    txBox = slide.shapes.add_textbox(left, top, width, height)
                    tf = txBox.text_frame
                    tf.text = '\n'.join([ln.replace('*', '').replace('#', '') for ln in body_lines])
                except Exception:
                    pass

    bio = BytesIO()
    try:
        prs.save(bio)
    except Exception as e:
        logger.exception('Error saving generated PPTX')
        raise
    bio.seek(0)
    return bio


@login_required(login_url='/login/')
def download_pptx_from_paper(request, pk):
    """Create and return a PPTX built from a saved paper's content (owner or staff only)."""
    paper = get_object_or_404(QuestionPaper, pk=pk)
    # permission check
    if paper.user != request.user and not request.user.is_staff:
        return HttpResponseForbidden('Not allowed')

    content = paper.content or ''
    try:
        prs_bytes = _build_pptx_from_text(content)
        filename = f'paper_{paper.pk}.pptx'
        return FileResponse(prs_bytes, as_attachment=True, filename=filename)
    except RuntimeError as re:
        logger.exception('PPTX build error for paper %s', paper.pk)
        return JsonResponse({'error': str(re)}, status=500)
    except Exception as e:
        logger.exception('Unexpected error building PPTX for paper %s', paper.pk)
        return JsonResponse({'error': 'Error generating PPTX: ' + str(e)}, status=500)


@require_POST
@login_required(login_url='/login/')
def generate_pptx_modern(request):
    """AI-driven, customizable PPTX generator (Gamma-style workflow)."""
    try:
        data = json.loads(request.body.decode('utf-8'))
        topic = (data.get('topic') or '').strip()
        style = (data.get('style') or 'modern').strip()
        slides = int(data.get('slides') or 10)
        if not topic:
            return JsonResponse({'error': 'Topic is required'}, status=400)

        # Ban check
        try:
            if hasattr(request.user, 'profile') and request.user.profile.banned:
                return JsonResponse({"error": "Your account has been banned from generating content."}, status=403)
        except Exception:
            pass

        # Prompt for AI: generate slide outline and content
        prompt = f"You are a professional presentation designer. Create a slide deck outline and content for the topic: '{topic}'.\n" \
                 f"Generate {slides} slides. For each slide, provide a title and 2-5 bullet points.\n" \
                 f"Format each slide as 'Slide 1: [Title]' followed by bullet points.\n" \
                 f"Style: {style}. Use engaging, clear, and visually appealing language.\n" \
                 "Do not use markdown or code blocks. Return plain text only."

        if not settings.GEMINI_API_KEY:
            return JsonResponse({'error': 'Server missing GEMINI_API_KEY'}, status=500)
        try:
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt)
            generated_text = getattr(response, 'text', None)
            if not generated_text:
                return JsonResponse({'error': 'No content generated'}, status=500)
        except Exception as e:
            logger.exception('Error calling generator for modern PPTX')
            return JsonResponse({'error': 'Generator error: ' + str(e)}, status=500)

        # Build PPTX with enhanced visuals
        try:
            prs_bytes = build_modern_pptx_from_text(generated_text, style)
            filename = 'presentation.pptx'
            return FileResponse(prs_bytes, as_attachment=True, filename=filename)
        except Exception as e:
            logger.exception('Error building modern PPTX')
            return JsonResponse({'error': 'Error generating PPTX: ' + str(e)}, status=500)
    except Exception as e:
        logger.exception('Error in generate_pptx_modern')
        return JsonResponse({'error': str(e)}, status=500)


def build_modern_pptx_from_text(text, style):
    """Parse AI output and build a visually rich PPTX with selected style."""
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.enum.text import PP_ALIGN
        from pptx.dml.color import RGBColor
    except ImportError:
        raise RuntimeError("python-pptx is not installed")
    
    # Parse slides: expect 'Slide X: Title' or numbered blocks
    slides = []
    import re
    blocks = re.split(r'\n\s*Slide \d+:', text)
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        title = lines[0]
        bullets = [ln.lstrip('-*0123456789. ').strip() for ln in lines[1:] if ln]
        slides.append({'title': title, 'bullets': bullets})

    # Style presets
    styles = {
        'modern': {
            'bg': RGBColor(26, 26, 26),
            'title': RGBColor(220, 38, 38),
            'bullet': RGBColor(255, 255, 255),
        },
        'classic': {
            'bg': RGBColor(240, 240, 255),
            'title': RGBColor(0, 51, 153),
            'bullet': RGBColor(30, 30, 30),
        },
        'minimal': {
            'bg': RGBColor(255, 255, 255),
            'title': RGBColor(30, 30, 30),
            'bullet': RGBColor(60, 60, 60),
        },
    }
    preset = styles.get(style, styles['modern'])

    prs = Presentation()
    title_layout = prs.slide_layouts[1] if len(prs.slide_layouts) > 1 else prs.slide_layouts[0]
    for s in slides:
        slide = prs.slides.add_slide(title_layout)
        # Set background color
        try:
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = preset['bg']
        except Exception:
            pass  # Some templates don't allow background editing
        
        # Title
        if slide.shapes.title:
            tframe = slide.shapes.title.text_frame
            tframe.clear()
            tframe.text = s['title']
            for p in tframe.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(32)
                    r.font.bold = True
                    r.font.color.rgb = preset['title']
        
        # Bullets
        if s['bullets'] and len(slide.shapes.placeholders) > 1:
            body_shape = slide.shapes.placeholders[1]
            tf = body_shape.text_frame
            tf.clear()
            tf.word_wrap = True
            for i, bullet in enumerate(s['bullets']):
                p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
                p.text = bullet
                p.font.size = Pt(20)
                p.alignment = PP_ALIGN.LEFT
                p.level = 0
                p.font.color.rgb = preset['bullet']
    
    bio = BytesIO()
    prs.save(bio)
    bio.seek(0)
    return bio


@login_required(login_url='/login/')
def task_generator(request):
    """Render the task generator page."""
    return render(request, 'papers/task_generator.html')


@require_POST
@login_required(login_url='/login/')
def generate_tasks(request):
    """Generate tasks based on subject, topic, and number of tasks."""
    try:
        data = json.loads(request.body.decode('utf-8'))
        subject = (data.get('subject') or '').strip()
        topic = (data.get('topic') or '').strip()
        num_tasks = int(data.get('num_tasks') or 5)
        difficulty = (data.get('difficulty') or 'medium').strip()
        
        if not subject or not topic:
            return JsonResponse({'error': 'Subject and topic are required'}, status=400)
        
        if num_tasks < 1 or num_tasks > 20:
            return JsonResponse({'error': 'Number of tasks must be between 1 and 20'}, status=400)
        
        # Ban check
        try:
            if hasattr(request.user, 'profile') and request.user.profile.banned:
                return JsonResponse({"error": "Your account has been banned from generating content."}, status=403)
        except Exception:
            pass
        
        # Build prompt for AI
        prompt = f"""You are an educational question generator. Generate {num_tasks} clear and concise questions ONLY (no answers, no solutions).

Subject: {subject}
Topic: {topic}
Difficulty Level: {difficulty}

Requirements:
1. Generate exactly {num_tasks} questions
2. Only provide QUESTIONS - do NOT include answers, solutions, or explanations
3. Questions should be clear, direct, and test understanding of {topic}
4. Make questions suitable for {difficulty} difficulty level
5. Each question should be numbered (1., 2., 3., etc.)
6. Questions should progressively increase in complexity

Format:
1. [Question text here]
2. [Question text here]
3. [Question text here]

Generate only the questions - teachers will provide answers separately."""

        if not settings.GEMINI_API_KEY:
            return JsonResponse({'error': 'Server missing GEMINI_API_KEY'}, status=500)
        
        try:
            logger.info(f"Generating tasks with prompt: {prompt}")
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt)
            generated_text = getattr(response, 'text', None)
            
            if not generated_text:
                logger.error(f"No text returned from Gemini API. Response: {response}")
                return JsonResponse({'error': 'No content generated by AI.'}, status=500)
            
            logger.info(f"Successfully generated tasks")
            return JsonResponse({'content': generated_text})
            
        except Exception as api_exc:
            logger.exception("Gemini API error during task generation")
            return JsonResponse({'error': f'AI generation error: {api_exc}'}, status=500)
    
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except ValueError as ve:
        return JsonResponse({'error': f'Invalid input: {ve}'}, status=400)
    except Exception as e:
        logger.exception("Error in generate_tasks")
        return JsonResponse({'error': str(e)}, status=500)


@require_POST
@login_required(login_url='/login/')
def download_tasks_pdf(request):
    """Download generated tasks as PDF"""
    try:
        data = json.loads(request.body.decode('utf-8'))
        content = data.get('content', '').strip()
        subject = data.get('subject', 'Subject').strip()
        topic = data.get('topic', 'Topic').strip()
        
        if not content:
            return JsonResponse({'error': 'No content to download'}, status=400)
        
        # Create PDF in memory
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, 
                              rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=72)
        
        # Container for PDF elements
        elements = []
        
        # Define styles
        styles = getSampleStyleSheet()
        
        # Custom title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor='#ff0040',
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        # Custom subtitle style
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=14,
            textColor='#666666',
            spaceAfter=6,
            alignment=TA_CENTER,
            fontName='Helvetica'
        )
        
        # Custom content style
        content_style = ParagraphStyle(
            'CustomContent',
            parent=styles['Normal'],
            fontSize=11,
            leading=16,
            spaceAfter=10,
            alignment=TA_LEFT,
            fontName='Helvetica'
        )
        
        # Add header
        elements.append(Paragraph("Lecture AI", title_style))
        elements.append(Paragraph(f"Questions - {subject}", subtitle_style))
        elements.append(Paragraph(f"Topic: {topic}", subtitle_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # Add a separator line
        elements.append(Paragraph("_" * 80, styles['Normal']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Process and add content
        lines = content.split('\n')
        for line in lines:
            if line.strip():
                # Escape HTML special characters
                line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                elements.append(Paragraph(line, content_style))
        
        elements.append(Spacer(1, 0.3*inch))
        elements.append(Paragraph("_" * 80, styles['Normal']))
        elements.append(Spacer(1, 0.1*inch))
        
        # Add footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=9,
            textColor='#999999',
            alignment=TA_CENTER,
            fontName='Helvetica-Oblique'
        )
        elements.append(Paragraph(f"Generated by Lecture AI | Teacher: {request.user.username}", footer_style))
        
        # Build PDF
        doc.build(elements)
        
        # Get PDF data
        pdf = buffer.getvalue()
        buffer.close()
        
        # Create response
        response = HttpResponse(pdf, content_type='application/pdf')
        filename = f"Questions_{subject}_{topic}.pdf".replace(' ', '_')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response
        
    except Exception as e:
        logger.exception("Error in download_tasks_pdf")
        return JsonResponse({'error': str(e)}, status=500)
