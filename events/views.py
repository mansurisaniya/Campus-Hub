from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Q
from .models import Event


def event_list_view(request):
    """
    Public-facing event listing page.
    Shows only Published events. Splits into upcoming and past.
    Supports filtering by category.
    """
    now = timezone.now()

    # Base queryset — only Published events
    published_qs = Event.objects.filter(status='Published').select_related('organizer', 'department')

    # Optional category filter
    selected_category = request.GET.get('category', '').strip()
    if selected_category:
        published_qs = published_qs.filter(category=selected_category)

    # Upcoming = end_datetime in the future (includes ongoing), sorted soonest first
    upcoming_events = published_qs.filter(end_datetime__gte=now).order_by('start_datetime')

    # Past = end_datetime has passed, sorted most-recent first
    past_events = published_qs.filter(end_datetime__lt=now).order_by('-start_datetime')

    # Category choices for filter dropdown
    category_choices = Event.CATEGORY_CHOICES

    context = {
        'upcoming_events': upcoming_events,
        'past_events': past_events,
        'selected_category': selected_category,
        'category_choices': category_choices,
        'now': now,
    }
    return render(request, 'events/event_list.html', context)


def event_detail_view(request, pk):
    """
    Single event detail page.
    Only Published events are visible to students/public.
    Draft and Cancelled events return 404.
    """
    event = get_object_or_404(Event, pk=pk, status='Published')
    now = timezone.now()

    # ------------------- Registration POST -------------------
    registration_message = None
    if request.method == "POST" and request.user.is_authenticated:
        # Ensure the user is a student
        try:
            student_profile = request.user.student_profile
        except Exception:
            student_profile = None
        if not student_profile:
            registration_message = ("error", "Only student accounts can register for events.")
        else:
            from .models import EventRegistration
            try:
                # Use get_or_create to avoid duplicate registration race
                reg, created = EventRegistration.objects.get_or_create(
                    event=event,
                    student=student_profile,
                    defaults={'status': 'Registered'}
                )
                if not created:
                    # Already exists – update status if cancelled and re-registration allowed
                    if reg.status == 'Cancelled':
                        reg.status = 'Registered'
                        reg.save()
                        registration_message = ("success", "Registration re‑activated.")
                    else:
                        registration_message = ("info", "You are already registered for this event.")
                else:
                    registration_message = ("success", "Successfully registered for the event.")
            except Exception as e:
                registration_message = ("error", str(e))
    elif request.method == "POST":
        registration_message = ("error", "You must be logged in to register.")
    # -------------------------------------------------------

    # Determine registration flags
    has_student_profile = request.user.is_authenticated and hasattr(request.user, 'student_profile')
    is_registered = False
    if has_student_profile:
        try:
            is_registered = event.registrations.filter(student=request.user.student_profile, status='Registered').exists()
        except Exception:
            is_registered = False

    context = {
        'event': event,
        'now': now,
        'is_upcoming': event.start_datetime > now,
        'is_ongoing': event.start_datetime <= now <= event.end_datetime,
        'is_past': event.end_datetime < now,
        'registration_message': registration_message,
        'has_student_profile': has_student_profile,
        'is_registered': is_registered,
    }

    return render(request, 'events/event_detail.html', context)

