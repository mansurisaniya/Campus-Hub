import os
import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from django.http import FileResponse, Http404

from departments.models import Department
from academics.models import Program
from .models import ContactMessage, Notice, AcademicCalendarEvent, Document
from .forms import ContactForm, NoticeForm, AcademicCalendarEventForm, DocumentForm


def home_view(request):
    stats = {
        'departments': Department.objects.filter(is_active=True).count() or 5,
        'programs': Program.objects.filter(is_active=True).count() or 12,
        'students': 14200,
        'faculty': 680,
    }
    
    features = [
        {
            'icon': 'bi-journal-check',
            'title': 'Student Services',
            'description': 'Access course materials, real-time timetable schedules, examination details, and academic notifications seamlessly.'
        },
        {
            'icon': 'bi-person-badge',
            'title': 'Academic Management',
            'description': 'Empower faculty with digital gradebooks, attendance tracking, syllabus management, and direct student communication.'
        },
        {
            'icon': 'bi-calendar-event',
            'title': 'Campus Activities',
            'description': 'Stay synchronized with campus workshops, guest lectures, cultural fests, sports tournaments, and club events.'
        },
        {
            'icon': 'bi-shield-check',
            'title': 'Digital University Services',
            'description': 'Unified, role-secured digital portal ensuring data privacy, streamlined administrative workflows, and 24/7 access.'
        }
    ]

    # Phase 5: Fetch latest 3 published notices & upcoming 3 events for homepage
    today = timezone.now().date()
    latest_notices = Notice.objects.filter(
        is_published=True,
        publication_date__lte=today
    ).filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)
    ).order_by('-publication_date', '-created_at')[:3]

    upcoming_events = AcademicCalendarEvent.objects.filter(
        is_published=True,
        end_date__gte=today
    ).order_by('start_date')[:4]

    return render(request, 'core/home.html', {
        'stats': stats,
        'features': features,
        'latest_notices': latest_notices,
        'upcoming_events': upcoming_events,
    })


def about_view(request):
    benefits = [
        {
            'title': 'Centralized Portal',
            'description': 'All academic records, communication, and administrative tasks unified under a single secure login.',
            'icon': 'bi-diagram-3'
        },
        {
            'title': 'Role-Based Dashboards',
            'description': 'Customized user interfaces tailored specifically for Students, Faculty members, and System Administrators.',
            'icon': 'bi-person-gear'
        },
        {
            'title': 'Modern Academic Hub',
            'description': 'Built on scalable technology to support modern university learning, digital submission, and real-time announcements.',
            'icon': 'bi-laptop'
        },
        {
            'title': 'High Security & Reliability',
            'description': 'Industry-standard encryption, strict access control, and robust data protection for all user accounts.',
            'icon': 'bi-lock'
        }
    ]
    return render(request, 'core/about.html', {'benefits': benefits})


def contact_view(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request, 
                "Thank you for getting in touch! Your message has been received and stored. Our administration team will respond shortly."
            )
            return redirect('core:contact')
        else:
            messages.error(request, "There was an error submitting your message. Please correct the fields below.")
    else:
        form = ContactForm()

    contact_info = {
        'address': 'CampusHub Tower, Academic Boulevard, Knowledge Park, Cyber City 380001',
        'email': 'support@campushub-portal.edu',
        'phone': '+1 (800) 555-CAMPUS / +1 (800) 555-2267',
        'hours': 'Monday – Friday: 8:30 AM – 5:30 PM (EST)'
    }

    return render(request, 'core/contact.html', {
        'form': form,
        'contact_info': contact_info
    })


# ==============================================================
# PHASE 5: NOTICES & CIRCULARS
# ==============================================================

def notice_list_view(request):
    today = timezone.now().date()
    is_admin = request.user.is_authenticated and (
        request.user.is_superuser or 
        getattr(getattr(request.user, 'profile', None), 'role', None) in ['admin', 'faculty']
    )

    if is_admin and request.GET.get('view_all') == '1':
        queryset = Notice.objects.all()
    else:
        # Only published and not expired
        queryset = Notice.objects.filter(
            is_published=True,
            publication_date__lte=today
        ).filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)
        )

    # Search & filters
    search_query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    dept_id = request.GET.get('department', '').strip()
    priority = request.GET.get('priority', '').strip()

    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )
    if category:
        queryset = queryset.filter(category=category)
    if dept_id:
        queryset = queryset.filter(department_id=dept_id)
    if priority:
        queryset = queryset.filter(priority=priority)

    paginator = Paginator(queryset, 8)
    page_number = request.GET.get('page')
    notices_page = paginator.get_page(page_number)

    departments = Department.objects.filter(is_active=True)
    categories = [c[0] for c in Notice.CATEGORY_CHOICES]

    return render(request, 'core/notices_list.html', {
        'notices': notices_page,
        'departments': departments,
        'categories': categories,
        'selected_category': category,
        'selected_dept': dept_id,
        'selected_priority': priority,
        'search_query': search_query,
        'is_admin': is_admin,
    })


def notice_detail_view(request, pk):
    notice = get_object_or_404(Notice, pk=pk)
    today = timezone.now().date()
    is_admin = request.user.is_authenticated and (
        request.user.is_superuser or 
        getattr(getattr(request.user, 'profile', None), 'role', None) in ['admin', 'faculty']
    )

    if not is_admin and (not notice.is_published or notice.publication_date > today or notice.is_expired):
        messages.error(request, "This notice is no longer accessible or has expired.")
        return redirect('core:notice_list')

    # Related notices in same category
    related_notices = Notice.objects.filter(
        category=notice.category,
        is_published=True
    ).exclude(pk=notice.pk)[:4]

    return render(request, 'core/notice_detail.html', {
        'notice': notice,
        'related_notices': related_notices,
        'is_admin': is_admin,
    })


@login_required
def notice_manage_view(request):
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    if not (request.user.is_superuser or user_role in ['admin', 'faculty']):
        messages.error(request, "Unauthorized access.")
        return redirect('core:notice_list')

    notices = Notice.objects.all().order_by('-created_at')
    return render(request, 'core/notice_manage.html', {'notices': notices})


@login_required
def notice_create_view(request):
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    if not (request.user.is_superuser or user_role in ['admin', 'faculty']):
        messages.error(request, "Unauthorized access.")
        return redirect('core:notice_list')

    if request.method == 'POST':
        form = NoticeForm(request.POST, request.FILES)
        if form.is_valid():
            notice = form.save(commit=False)
            notice.created_by = request.user
            notice.save()
            messages.success(request, f"Notice '{notice.title}' has been successfully created!")
            return redirect('core:notice_detail', pk=notice.pk)
    else:
        form = NoticeForm(initial={'publication_date': timezone.now().date(), 'is_published': True})

    return render(request, 'core/notice_form.html', {'form': form, 'title': 'Publish New Notice / Circular'})


@login_required
def notice_edit_view(request, pk):
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    if not (request.user.is_superuser or user_role in ['admin', 'faculty']):
        messages.error(request, "Unauthorized access.")
        return redirect('core:notice_list')

    notice = get_object_or_404(Notice, pk=pk)
    if request.method == 'POST':
        form = NoticeForm(request.POST, request.FILES, instance=notice)
        if form.is_valid():
            form.save()
            messages.success(request, f"Notice '{notice.title}' updated successfully.")
            return redirect('core:notice_detail', pk=notice.pk)
    else:
        form = NoticeForm(instance=notice)

    return render(request, 'core/notice_form.html', {'form': form, 'notice': notice, 'title': 'Edit Notice'})


# ==============================================================
# PHASE 5: ACADEMIC CALENDAR
# ==============================================================

def academic_calendar_view(request):
    today = timezone.now().date()
    is_admin = request.user.is_authenticated and (
        request.user.is_superuser or 
        getattr(getattr(request.user, 'profile', None), 'role', None) in ['admin', 'faculty']
    )

    if is_admin and request.GET.get('view_all') == '1':
        queryset = AcademicCalendarEvent.objects.all()
    else:
        queryset = AcademicCalendarEvent.objects.filter(is_published=True)

    # Filters
    event_type = request.GET.get('event_type', '').strip()
    month = request.GET.get('month', '').strip()
    year = request.GET.get('year', '').strip()
    dept_id = request.GET.get('department', '').strip()

    if event_type:
        queryset = queryset.filter(event_type=event_type)
    if dept_id:
        queryset = queryset.filter(department_id=dept_id)
    if month and month.isdigit():
        queryset = queryset.filter(start_date__month=int(month))
    if year and year.isdigit():
        queryset = queryset.filter(start_date__year=int(year))

    events = queryset.order_by('start_date')

    # Available months and event types for dropdown
    event_types = [e[0] for e in AcademicCalendarEvent.EVENT_TYPE_CHOICES]
    departments = Department.objects.filter(is_active=True)

    return render(request, 'core/academic_calendar.html', {
        'events': events,
        'event_types': event_types,
        'departments': departments,
        'selected_type': event_type,
        'selected_month': month,
        'selected_year': year,
        'selected_dept': dept_id,
        'today': today,
        'is_admin': is_admin,
    })


@login_required
def academic_calendar_create_view(request):
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    if not (request.user.is_superuser or user_role in ['admin', 'faculty']):
        messages.error(request, "Unauthorized access.")
        return redirect('core:academic_calendar')

    if request.method == 'POST':
        form = AcademicCalendarEventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, f"Calendar Event '{event.title}' created successfully!")
            return redirect('core:academic_calendar')
    else:
        form = AcademicCalendarEventForm(initial={'start_date': timezone.now().date(), 'end_date': timezone.now().date(), 'is_published': True})

    return render(request, 'core/calendar_form.html', {'form': form, 'title': 'Add Academic Calendar Event'})


@login_required
def academic_calendar_edit_view(request, pk):
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    if not (request.user.is_superuser or user_role in ['admin', 'faculty']):
        messages.error(request, "Unauthorized access.")
        return redirect('core:academic_calendar')

    event = get_object_or_404(AcademicCalendarEvent, pk=pk)
    if request.method == 'POST':
        form = AcademicCalendarEventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, f"Calendar Event '{event.title}' updated successfully!")
            return redirect('core:academic_calendar')
    else:
        form = AcademicCalendarEventForm(instance=event)

    return render(request, 'core/calendar_form.html', {'form': form, 'event': event, 'title': 'Edit Calendar Event'})


# ==============================================================
# PHASE 5: DIGITAL DOCUMENT CENTER
# ==============================================================

def document_list_view(request):
    is_admin = request.user.is_authenticated and (
        request.user.is_superuser or 
        getattr(getattr(request.user, 'profile', None), 'role', None) in ['admin', 'faculty']
    )

    if is_admin and request.GET.get('view_all') == '1':
        queryset = Document.objects.all()
    else:
        queryset = Document.objects.filter(is_published=True)

    search_query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    dept_id = request.GET.get('department', '').strip()

    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )
    if category:
        queryset = queryset.filter(category=category)
    if dept_id:
        queryset = queryset.filter(department_id=dept_id)

    paginator = Paginator(queryset, 10)
    page_number = request.GET.get('page')
    documents_page = paginator.get_page(page_number)

    categories = [c[0] for c in Document.CATEGORY_CHOICES]
    departments = Department.objects.filter(is_active=True)

    return render(request, 'core/documents_list.html', {
        'documents': documents_page,
        'categories': categories,
        'departments': departments,
        'selected_category': category,
        'selected_dept': dept_id,
        'search_query': search_query,
        'is_admin': is_admin,
    })


def document_download_view(request, pk):
    doc = get_object_or_404(Document, pk=pk)

    # Security check: If restricted, user must be authenticated
    if doc.is_restricted and not request.user.is_authenticated:
        messages.warning(request, "This official university document is restricted to authenticated students and faculty members. Please log in to download.")
        return redirect('accounts:login')

    if not doc.is_published:
        is_admin = request.user.is_authenticated and (
            request.user.is_superuser or 
            getattr(getattr(request.user, 'profile', None), 'role', None) in ['admin', 'faculty']
        )
        if not is_admin:
            raise Http404("Document is not published.")

    if not doc.file or not os.path.exists(doc.file.path):
        messages.error(request, "The requested file could not be found on the server.")
        return redirect('core:document_list')

    # Increment download count
    doc.downloads_count += 1
    doc.save(update_fields=['downloads_count'])

    filename = os.path.basename(doc.file.name)
    response = FileResponse(open(doc.file.path, 'rb'), as_attachment=True, filename=filename)
    return response


@login_required
def document_upload_view(request):
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    if not (request.user.is_superuser or user_role in ['admin', 'faculty']):
        messages.error(request, "Unauthorized access.")
        return redirect('core:document_list')

    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            doc.save()
            messages.success(request, f"Document '{doc.title}' has been successfully uploaded!")
            return redirect('core:document_list')
    else:
        form = DocumentForm(initial={'is_published': True})

    return render(request, 'core/document_form.html', {'form': form, 'title': 'Upload University Document'})


def error_404_view(request, exception=None):
    return render(request, 'errors/404.html', status=404)


def error_403_view(request, exception=None):
    return render(request, 'errors/403.html', status=403)


def error_500_view(request):
    return render(request, 'errors/500.html', status=500)
