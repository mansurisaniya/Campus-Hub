import os
from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import JsonResponse, FileResponse, Http404
from django.utils import timezone

from departments.models import Department
from academics.models import Program
from accounts.models import StudentProfile, UserProfile
from core.models import Notice, AcademicCalendarEvent
from .models import Admission, AdmissionStatusHistory
from .forms import AdmissionApplicationForm, AdmissionStatusUpdateForm, PublicApplicationTrackForm


def is_admin_user(user):
    return user.is_authenticated and (
        user.is_superuser or 
        getattr(getattr(user, 'profile', None), 'role', None) == 'admin'
    )


# ==============================================================
# PUBLIC ADMISSIONS OVERVIEW & PORTAL
# ==============================================================

def admissions_overview_view(request):
    """
    Public admissions landing page:
    - Admission announcements
    - Available active programs with eligibility and fee information
    - Department information
    - Application instructions and required documents
    - Important calendar dates
    """
    departments = Department.objects.filter(is_active=True).prefetch_related('programs')
    active_programs = Program.objects.filter(is_active=True).select_related('department')

    # Important dates from AcademicCalendarEvent
    today = timezone.now().date()
    calendar_dates = AcademicCalendarEvent.objects.filter(
        is_published=True,
        event_type__in=['Registration Deadline', 'Semester Start', 'Academic Activity'],
        end_date__gte=today
    ).order_by('start_date')[:5]

    # Admission-specific notices
    admission_notices = Notice.objects.filter(
        is_published=True,
        category='Admission',
        publication_date__lte=today
    ).filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)
    ).order_by('-publication_date')[:4]

    return render(request, 'admissions/overview.html', {
        'departments': departments,
        'programs': active_programs,
        'calendar_dates': calendar_dates,
        'admission_notices': admission_notices,
        'current_cycle': '2026-2027 Academic Year',
    })


# ==============================================================
# ONLINE APPLICATION SUBMISSION
# ==============================================================

def admission_apply_view(request):
    """
    Multi-section online application form:
    - Section A: Personal Information
    - Section B: Academic Information
    - Section C: Program Selection
    - Section D: Documents
    """
    selected_program_id = request.GET.get('program')
    initial_data = {'academic_year': '2026-2027'}

    if selected_program_id and selected_program_id.isdigit():
        try:
            prog = Program.objects.get(pk=int(selected_program_id), is_active=True)
            initial_data['program'] = prog
            initial_data['department'] = prog.department
        except Program.DoesNotExist:
            pass

    # If logged-in user, pre-fill some personal details
    if request.user.is_authenticated:
        initial_data['applicant_name'] = request.user.get_full_name() or request.user.username
        initial_data['email'] = request.user.email
        if hasattr(request.user, 'profile') and request.user.profile.phone_number:
            initial_data['phone'] = request.user.profile.phone_number

    if request.method == 'POST':
        form = AdmissionApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            if request.user.is_authenticated:
                application.user = request.user
            application.status = 'Submitted'
            application.save()

            # Record initial status in history
            AdmissionStatusHistory.objects.create(
                admission=application,
                previous_status='None',
                new_status='Submitted',
                changed_by=request.user if request.user.is_authenticated else None,
                remarks='Application submitted successfully via CampusHub Online Admissions.'
            )

            messages.success(
                request,
                f"Your admission application has been submitted successfully! Your Application Number is: {application.application_number}."
            )
            return redirect('admissions:confirmation', application_number=application.application_number)
        else:
            messages.error(request, "There were errors in your application form. Please review the highlighted fields below.")
    else:
        form = AdmissionApplicationForm(initial=initial_data)

    return render(request, 'admissions/application_form.html', {
        'form': form,
        'departments': Department.objects.filter(is_active=True),
        'programs': Program.objects.filter(is_active=True),
    })


def admission_confirmation_view(request, application_number):
    application = get_object_or_404(Admission, application_number=application_number)
    return render(request, 'admissions/confirmation.html', {
        'application': application
    })


# ==============================================================
# SECURE APPLICATION STATUS TRACKING
# ==============================================================

def admission_track_view(request):
    """
    Secure application tracking:
    - If user is authenticated, lists user's applications
    - For public tracking, requires application_number + verification factor (DOB or Email)
    - Never exposes applicant information based on application number alone
    """
    user_applications = []
    if request.user.is_authenticated:
        user_applications = Admission.objects.filter(
            Q(user=request.user) | Q(email__iexact=request.user.email)
        ).select_related('program', 'department')

    tracked_application = None
    verification_error = None

    if request.method == 'POST':
        form = PublicApplicationTrackForm(request.POST)
        if form.is_valid():
            app_num = form.cleaned_data['application_number'].strip()
            verif = form.cleaned_data['verification_factor'].strip()

            try:
                candidate = Admission.objects.select_related('program', 'department').get(
                    application_number__iexact=app_num
                )
                # Verify factor: must match email OR date_of_birth
                matches_email = (candidate.email.lower() == verif.lower())
                matches_dob = (str(candidate.date_of_birth) == verif)

                if matches_email or matches_dob:
                    tracked_application = candidate
                else:
                    verification_error = "The verification factor (Date of Birth or Email) does not match this application record."
            except Admission.DoesNotExist:
                verification_error = f"No application record found with application number '{app_num}'."
    else:
        form = PublicApplicationTrackForm()

    return render(request, 'admissions/track_status.html', {
        'form': form,
        'tracked_application': tracked_application,
        'user_applications': user_applications,
        'verification_error': verification_error,
    })


# ==============================================================
# SECURE DOCUMENT ACCESS
# ==============================================================

def admission_document_download_view(request, admission_id, doc_type):
    application = get_object_or_404(Admission, pk=admission_id)
    is_admin = is_admin_user(request.user)
    is_owner = request.user.is_authenticated and (
        application.user == request.user or application.email.lower() == request.user.email.lower()
    )

    if not (is_admin or is_owner):
        raise Http404("Unauthorized access to application documents.")

    doc_field_map = {
        'marksheet': application.marksheet,
        'identity': application.identity_document,
        'photo': application.photograph,
        'additional': application.additional_document,
    }

    target_file = doc_field_map.get(doc_type)
    if not target_file or not os.path.exists(target_file.path):
        raise Http404("Document file not found.")

    return FileResponse(open(target_file.path, 'rb'), as_attachment=False)


# ==============================================================
# ADMIN ADMISSION DASHBOARD & MANAGEMENT
# ==============================================================

@login_required
def admin_admissions_dashboard_view(request):
    if not is_admin_user(request.user):
        messages.error(request, "Access restricted to University Admission Administrators.")
        return redirect('core:home')

    queryset = Admission.objects.select_related('program', 'department').order_by('-created_at')

    # Database-driven statistics
    stats = {
        'total': Admission.objects.count(),
        'submitted': Admission.objects.filter(status='Submitted').count(),
        'under_review': Admission.objects.filter(status='Under Review').count(),
        'documents_required': Admission.objects.filter(status='Documents Required').count(),
        'approved': Admission.objects.filter(status='Approved').count(),
        'rejected': Admission.objects.filter(status='Rejected').count(),
        'withdrawn': Admission.objects.filter(status='Withdrawn').count(),
    }

    # Filters
    search_q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    dept_filter = request.GET.get('department', '').strip()
    prog_filter = request.GET.get('program', '').strip()
    year_filter = request.GET.get('year', '').strip()

    if search_q:
        queryset = queryset.filter(
            Q(applicant_name__icontains=search_q) |
            Q(application_number__icontains=search_q) |
            Q(email__icontains=search_q) |
            Q(phone__icontains=search_q)
        )
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    if dept_filter:
        queryset = queryset.filter(department_id=dept_filter)
    if prog_filter:
        queryset = queryset.filter(program_id=prog_filter)
    if year_filter:
        queryset = queryset.filter(academic_year=year_filter)

    paginator = Paginator(queryset, 10)
    page_number = request.GET.get('page')
    applications_page = paginator.get_page(page_number)

    departments = Department.objects.filter(is_active=True)
    programs = Program.objects.filter(is_active=True)
    academic_years = Admission.objects.values_list('academic_year', flat=True).distinct()

    return render(request, 'admissions/admin_dashboard.html', {
        'stats': stats,
        'applications': applications_page,
        'departments': departments,
        'programs': programs,
        'academic_years': academic_years,
        'selected_status': status_filter,
        'selected_dept': dept_filter,
        'selected_prog': prog_filter,
        'selected_year': year_filter,
        'search_query': search_q,
    })


@login_required
def admin_admission_detail_view(request, pk):
    if not is_admin_user(request.user):
        messages.error(request, "Access restricted to University Admission Administrators.")
        return redirect('core:home')

    admission = get_object_or_404(Admission.objects.select_related('program', 'department'), pk=pk)
    status_history = admission.status_history.select_related('changed_by').order_by('-created_at')

    if request.method == 'POST':
        form = AdmissionStatusUpdateForm(request.POST, instance=admission)
        if form.is_valid():
            new_status = form.cleaned_data['status']
            reason = form.cleaned_data.get('status_change_reason') or form.cleaned_data.get('admin_remarks', '')
            prev_status = admission.status

            updated_admission = form.save(commit=False)
            updated_admission.reviewed_by = request.user
            updated_admission.reviewed_at = timezone.now()
            updated_admission.save()

            # Record status history
            if prev_status != new_status or reason:
                AdmissionStatusHistory.objects.create(
                    admission=updated_admission,
                    previous_status=prev_status,
                    new_status=new_status,
                    changed_by=request.user,
                    remarks=reason
                )

            messages.success(request, f"Application {admission.application_number} status updated to '{new_status}'.")
            return redirect('admissions:admin_detail', pk=admission.pk)
    else:
        form = AdmissionStatusUpdateForm(instance=admission)

    # Check if student account already exists for this applicant email
    existing_student_profile = StudentProfile.objects.filter(user__email__iexact=admission.email).first()

    return render(request, 'admissions/admin_detail.html', {
        'admission': admission,
        'form': form,
        'status_history': status_history,
        'existing_student_profile': existing_student_profile,
    })


@login_required
def admin_admission_enroll_view(request, pk):
    """
    Explicit admin-controlled enrollment workflow:
    Converts an APPROVED admission into an enrolled StudentProfile and User account.
    """
    if not is_admin_user(request.user):
        messages.error(request, "Access restricted to University Admission Administrators.")
        return redirect('core:home')

    admission = get_object_or_404(Admission, pk=pk)

    if admission.status != 'Approved':
        messages.warning(request, "Only 'Approved' applications can proceed with enrollment.")
        return redirect('admissions:admin_detail', pk=admission.pk)

    if request.method == 'POST':
        # Check if user already exists
        base_username = admission.email.split('@')[0]
        username = base_username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{counter}"
            counter += 1

        # Generate unique Student ID
        year = timezone.now().year
        last_stu = StudentProfile.objects.filter(student_id__startswith=f"STU-{year}-").order_by('-student_id').first()
        if last_stu:
            try:
                seq = int(last_stu.student_id.split('-')[-1]) + 1
            except (ValueError, IndexError):
                seq = StudentProfile.objects.count() + 1
        else:
            seq = 101
        student_id = f"STU-{year}-{seq:03d}"

        # Create User account
        user = User.objects.create_user(
            username=username,
            email=admission.email,
            password='CampusHubPassword123!',
            first_name=admission.applicant_name.split(' ')[0],
            last_name=' '.join(admission.applicant_name.split(' ')[1:]) if ' ' in admission.applicant_name else ''
        )

        user_profile, _ = UserProfile.objects.get_or_create(user=user)
        user_profile.role = 'student'
        user_profile.phone_number = admission.phone
        user_profile.save()

        # Create StudentProfile
        student_profile = StudentProfile.objects.create(
            user=user,
            student_id=student_id,
            department=admission.department,
            program=admission.program,
            semester=1,
            admission_year=year,
            date_of_birth=admission.date_of_birth,
            gender=admission.gender,
            phone=admission.phone,
            address=admission.address,
            enrollment_status='Active'
        )

        # Link admission to created user
        admission.user = user
        admission.save()

        messages.success(
            request,
            f"Successfully enrolled applicant {admission.applicant_name}! "
            f"Student ID: {student_id}, Username: {username}."
        )
        return redirect('accounts:student_directory')

    return render(request, 'admissions/admin_enroll_confirm.html', {
        'admission': admission
    })


# Helper JSON API for dynamic dropdowns
def api_programs_by_department(request, department_id):
    programs = Program.objects.filter(department_id=department_id, is_active=True).values('id', 'name', 'code', 'degree_type')
    return JsonResponse({'programs': list(programs)})
