import json
import logging

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .services import get_assistant_response

logger = logging.getLogger(__name__)

MAX_QUESTION_LENGTH = 500


@login_required
def chat_view(request):
    """Render the Campus Assistant chat interface."""
    categories = [
        {'title': 'Admissions', 'description': 'Process, programs & how to apply', 'icon': 'mortarboard'},
        {'title': 'Departments & Courses', 'description': 'Explore active departments & degrees', 'icon': 'journal-bookmark'},
        {'title': 'Scholarships', 'description': 'Funding options & eligibility', 'icon': 'award'},
        {'title': 'Fees & Payments', 'description': 'Tuition structure & payment info', 'icon': 'credit-card'},
        {'title': 'Academic Calendar', 'description': 'Key semester dates & holidays', 'icon': 'calendar-event'},
        {'title': 'Events & Activities', 'description': 'Upcoming workshops & campus fests', 'icon': 'calendar2-week'},
        {'title': 'Campus Facilities', 'description': 'Hostels, labs, cafeteria & services', 'icon': 'building'},
        {'title': 'Library Information', 'description': 'Books, catalog & library timings', 'icon': 'book'},
        {'title': 'Faculty Information', 'description': 'Professors & department directory', 'icon': 'people'},
        {'title': 'Rules & Regulations', 'description': 'University guidelines & policies', 'icon': 'shield-check'},
        {'title': 'Career & Placements', 'description': 'Internships & job opportunities', 'icon': 'briefcase'},
        {'title': 'Achievements & News', 'description': 'Latest notices & announcements', 'icon': 'newspaper'},
    ]
    return render(request, 'campus_assistant/chat.html', {'categories': categories})


def _extract_question(request):
    """Extract and validate question text from JSON or form-encoded POST body."""
    if 'question' in request.POST or 'message' in request.POST:
        raw = request.POST.get('question') or request.POST.get('message') or ''
        return raw.strip(), None

    if not request.body:
        return '', None

    try:
        body_text = request.body.decode('utf-8')
    except UnicodeDecodeError:
        return None, JsonResponse({'error': 'Invalid UTF-8 request body.'}, status=400)

    try:
        payload = json.loads(body_text)
    except json.JSONDecodeError:
        return None, JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    if not isinstance(payload, dict):
        return None, JsonResponse({'error': 'JSON body must be an object.'}, status=400)

    raw_question = payload.get('question')
    if raw_question is None:
        raw_question = payload.get('message', '')

    if not isinstance(raw_question, str):
        return None, JsonResponse({'error': 'Question must be a string.'}, status=400)

    return raw_question.strip(), None


@require_POST
@login_required
def chat_api(request):
    """Handle AJAX POST from frontend and return JSON answer."""
    question, error_response = _extract_question(request)
    if error_response is not None:
        return error_response

    if not question:
        return JsonResponse({'error': 'Empty question.'}, status=400)

    if len(question) > MAX_QUESTION_LENGTH:
        return JsonResponse(
            {'error': f'Question too long (max {MAX_QUESTION_LENGTH} characters).'},
            status=400,
        )

    try:
        chat_context = dict(request.session.get('assistant_context') or {})
        result = get_assistant_response(question, user=request.user, context=chat_context)
        request.session['assistant_context'] = chat_context
        return JsonResponse(result)
    except Exception:
        logger.exception("Unhandled error in campus_assistant.chat_api")
        return JsonResponse(
            {'error': 'Unable to process your question right now. Please try again.'},
            status=500,
        )
