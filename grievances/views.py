import os
from datetime import date, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import JsonResponse, FileResponse, Http404
from django.utils import timezone

from departments.models import Department
from accounts.models import StudentProfile, FacultyProfile
from .models import (
    ComplaintCategory, IssueType, Complaint,
    ComplaintStatusHistory, ComplaintFollowUp
)
from .forms import (
    ComplaintSubmissionForm, ComplaintFollowUpForm,
    AdminComplaintReviewForm
)


def get_student_profile(user):
    if not user.is_authenticated:
        return None
    return getattr(user, 'student_profile', None)


def is_grievance_admin(user):
    return user.is_authenticated and (
        user.is_superuser or 
        getattr(getattr(user, 'profile', None), 'role', None) == 'admin'
    )


# ==============================================================
# STUDENT COMPLAINTS DASHBOARD & WORKFLOW
# ==============================================================

@login_required
def student_complaints_dashboard_view(request):
    """
    Student complaints hub:
    - Only authenticated students
    - Database statistics for student's own complaints
    - List of complaints with status badges
    """
    student_profile = get_student_profile(request.user)
    if not student_profile:
        messages.error(request, "Only registered students have access to the Student Grievance Portal.")
        return redirect('core:home')

    user_complaints = Complaint.objects.filter(student=student_profile).select_related(
        'category', 'issue_type', 'department'
    ).order_by('-created_at')

    # Metrics
    stats = {
        'total': user_complaints.count(),
        'pending': user_complaints.filter(status__in=['Submitted', 'Under Review', 'More Information Required']).count(),
        'in_progress': user_complaints.filter(status__in=['Assigned', 'In Progress']).count(),
        'resolved': user_complaints.filter(status__in=['Resolved', 'Closed']).count(),
    }

    # Filter by status
    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        user_complaints = user_complaints.filter(status=status_filter)

    paginator = Paginator(user_complaints, 10)
    page_number = request.GET.get('page')
    complaints_page = paginator.get_page(page_number)

    return render(request, 'grievances/student_dashboard.html', {
        'student': student_profile,
        'complaints': complaints_page,
        'stats': stats,
        'selected_status': status_filter,
    })


@login_required
def student_complaint_create_view(request):
    """
    Structured Complaint Form:
    - Layered abuse prevention
    - Authentication verification
    - Rate limiting check
    - Duplicate detection warning
    - Meaningful text validation
    """
    student_profile = get_student_profile(request.user)
    if not student_profile:
        messages.error(request, "Access Denied: Only registered student accounts can submit grievances.")
        return redirect('core:home')

    # RATE LIMITING: Check if student has submitted 3 or more complaints within the last 15 minutes
    fifteen_mins_ago = timezone.now() - timedelta(minutes=15)
    recent_submissions = Complaint.objects.filter(
        student=student_profile,
        created_at__gte=fifteen_mins_ago
    ).count()

    if recent_submissions >= 3:
        messages.warning(
            request,
            "Rate Limit Reached: You have submitted multiple complaints within a short window. "
            "To allow our grievance committee adequate time to evaluate each issue, please wait 15 minutes before submitting another report."
        )
        return redirect('grievances:student_dashboard')

    duplicate_warning_complaint = None

    if request.method == 'POST':
        form = ComplaintSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            cat = form.cleaned_data['category']
            issue = form.cleaned_data['issue_type']
            location = form.cleaned_data['location'].strip()
            confirm_dup = form.cleaned_data.get('confirm_duplicate', False)

            # DUPLICATE DETECTION: Check if student has an existing UNRESOLVED complaint with same category, issue type, and similar location
            unresolved_statuses = ['Submitted', 'Under Review', 'More Information Required', 'Assigned', 'In Progress']
            similar_existing = Complaint.objects.filter(
                student=student_profile,
                category=cat,
                issue_type=issue,
                location__icontains=location,
                status__in=unresolved_statuses
            ).first()

            if similar_existing and not confirm_dup:
                duplicate_warning_complaint = similar_existing
                # Re-render with warning and confirmation button
                return render(request, 'grievances/student_complaint_form.html', {
                    'form': form,
                    'duplicate_warning_complaint': duplicate_warning_complaint,
                    'categories': ComplaintCategory.objects.filter(is_active=True),
                })

            complaint = form.save(commit=False)
            complaint.student = student_profile

            # Suggested priority & safety flag from IssueType
            complaint.priority = issue.suggested_priority
            if issue.is_safety_related:
                complaint.is_safety_flagged = True
                if complaint.priority not in ['High', 'Critical']:
                    complaint.priority = 'High'

            complaint.status = 'Submitted'
            complaint.save()

            # Record initial history
            ComplaintStatusHistory.objects.create(
                complaint=complaint,
                previous_status='None',
                new_status='Submitted',
                changed_by=request.user,
                remarks='Complaint lodged by student via CampusHub Grievance Portal.'
            )

            messages.success(
                request,
                f"Your complaint has been submitted successfully with reference ID: {complaint.complaint_number}. "
                "Our grievance committee will review the matter promptly."
            )
            return redirect('grievances:student_detail', complaint_number=complaint.complaint_number)
        else:
            messages.error(request, "Please resolve the errors highlighted below.")
    else:
        form = ComplaintSubmissionForm()

    return render(request, 'grievances/student_complaint_form.html', {
        'form': form,
        'categories': ComplaintCategory.objects.filter(is_active=True),
        'duplicate_warning_complaint': duplicate_warning_complaint,
    })


@login_required
def student_complaint_detail_view(request, complaint_number):
    """
    Detailed Complaint Page for Student:
    - Ensures students can only view their own complaint
    - Excludes internal admin notes
    - Allows student to provide additional info when requested
    """
    student_profile = get_student_profile(request.user)
    if not student_profile:
        raise Http404("Student profile not found.")

    complaint = get_object_or_404(
        Complaint.objects.select_related('category', 'issue_type', 'department', 'assigned_department'),
        complaint_number=complaint_number,
        student=student_profile
    )

    # Public history only (excluding internal only remarks)
    public_history = complaint.status_history.filter(is_internal_only=False).order_by('-created_at')
    followups = complaint.followups.select_related('sender').order_by('created_at')

    # Follow-up form when additional info is requested
    if request.method == 'POST':
        followup_form = ComplaintFollowUpForm(request.POST, request.FILES)
        if followup_form.is_valid():
            fup = followup_form.save(commit=False)
            fup.complaint = complaint
            fup.sender = request.user
            fup.is_from_student = True
            fup.save()

            # Update status back to 'Under Review' if was 'More Information Required'
            if complaint.status == 'More Information Required':
                prev_st = complaint.status
                complaint.status = 'Under Review'
                complaint.save(update_fields=['status', 'updated_at'])

                ComplaintStatusHistory.objects.create(
                    complaint=complaint,
                    previous_status=prev_st,
                    new_status='Under Review',
                    changed_by=request.user,
                    remarks='Student provided additional information in response to the committee inquiry.'
                )

            messages.success(request, "Your follow-up information has been communicated to the grievance committee.")
            return redirect('grievances:student_detail', complaint_number=complaint.complaint_number)
    else:
        followup_form = ComplaintFollowUpForm()

    return render(request, 'grievances/student_detail.html', {
        'complaint': complaint,
        'public_history': public_history,
        'followups': followups,
        'followup_form': followup_form,
    })


@login_required
def complaint_attachment_download_view(request, complaint_number):
    complaint = get_object_or_404(Complaint, complaint_number=complaint_number)
    user = request.user

    is_student_owner = hasattr(user, 'student_profile') and complaint.student == user.student_profile
    is_assigned = (complaint.assigned_to == user)
    is_admin = is_grievance_admin(user)

    if not (is_student_owner or is_assigned or is_admin):
        raise Http404("Unauthorized file request.")

    if not complaint.attachment or not os.path.exists(complaint.attachment.path):
        raise Http404("Attachment not found.")

    return FileResponse(open(complaint.attachment.path, 'rb'), as_attachment=False)


# ==============================================================
# ADMIN GRIEVANCE DASHBOARD & COMMITTEE RESOLUTION
# ==============================================================

@login_required
def admin_grievance_dashboard_view(request):
    if not is_grievance_admin(request.user):
        messages.error(request, "Access restricted to Grievance Committee Administrators.")
        return redirect('core:home')

    queryset = Complaint.objects.select_related(
        'student', 'student__user', 'category', 'issue_type', 'department', 'assigned_to', 'assigned_department'
    ).order_by('-created_at')

    stats = {
        'total': Complaint.objects.count(),
        'new': Complaint.objects.filter(status='Submitted').count(),
        'under_review': Complaint.objects.filter(status='Under Review').count(),
        'more_info': Complaint.objects.filter(status='More Information Required').count(),
        'unassigned': Complaint.objects.filter(assigned_to__isnull=True).exclude(status__in=['Resolved', 'Closed', 'Rejected']).count(),
        'in_progress': Complaint.objects.filter(status__in=['Assigned', 'In Progress']).count(),
        'resolved': Complaint.objects.filter(status='Resolved').count(),
        'closed': Complaint.objects.filter(status='Closed').count(),
        'rejected': Complaint.objects.filter(status='Rejected').count(),
        'safety_flagged': Complaint.objects.filter(is_safety_flagged=True).count(),
    }

    # Filters
    search_q = request.GET.get('q', '').strip()
    cat_filter = request.GET.get('category', '').strip()
    issue_filter = request.GET.get('issue_type', '').strip()
    dept_filter = request.GET.get('department', '').strip()
    status_filter = request.GET.get('status', '').strip()
    priority_filter = request.GET.get('priority', '').strip()
    safety_only = request.GET.get('safety', '').strip()

    if search_q:
        queryset = queryset.filter(
            Q(complaint_number__icontains=search_q) |
            Q(subject__icontains=search_q) |
            Q(location__icontains=search_q) |
            Q(student__student_id__icontains=search_q) |
            Q(student__user__first_name__icontains=search_q) |
            Q(student__user__last_name__icontains=search_q)
        )
    if cat_filter:
        queryset = queryset.filter(category_id=cat_filter)
    if issue_filter:
        queryset = queryset.filter(issue_type_id=issue_filter)
    if dept_filter:
        queryset = queryset.filter(department_id=dept_filter)
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    if priority_filter:
        queryset = queryset.filter(priority=priority_filter)
    if safety_only == '1':
        queryset = queryset.filter(is_safety_flagged=True)

    paginator = Paginator(queryset, 10)
    page_number = request.GET.get('page')
    complaints_page = paginator.get_page(page_number)

    categories = ComplaintCategory.objects.filter(is_active=True)
    departments = Department.objects.filter(is_active=True)
    issue_types = IssueType.objects.filter(is_active=True)

    return render(request, 'grievances/admin_dashboard.html', {
        'stats': stats,
        'complaints': complaints_page,
        'categories': categories,
        'departments': departments,
        'issue_types': issue_types,
        'selected_cat': cat_filter,
        'selected_issue': issue_filter,
        'selected_dept': dept_filter,
        'selected_status': status_filter,
        'selected_priority': priority_filter,
        'search_query': search_q,
        'safety_only': safety_only,
    })


@login_required
def admin_complaint_detail_view(request, complaint_number):
    if not is_grievance_admin(request.user):
        messages.error(request, "Access restricted to Grievance Committee Administrators.")
        return redirect('core:home')

    complaint = get_object_or_404(
        Complaint.objects.select_related(
            'student', 'student__user', 'student__department', 'student__program',
            'category', 'issue_type', 'department', 'assigned_to', 'assigned_department'
        ),
        complaint_number=complaint_number
    )

    status_history = complaint.status_history.select_related('changed_by').order_by('-created_at')
    followups = complaint.followups.select_related('sender').order_by('created_at')

    if request.method == 'POST':
        form = AdminComplaintReviewForm(request.POST, instance=complaint)
        if form.is_valid():
            prev_status = complaint.status
            new_status = form.cleaned_data['status']
            status_notes = form.cleaned_data.get('status_notes', '')

            updated_complaint = form.save(commit=False)

            # If resolved or closed, set resolved_at timestamp
            if new_status in ['Resolved', 'Closed'] and not updated_complaint.resolved_at:
                updated_complaint.resolved_at = timezone.now()
            elif new_status not in ['Resolved', 'Closed']:
                updated_complaint.resolved_at = None

            updated_complaint.save()

            # Record audit status history
            if prev_status != new_status or status_notes:
                ComplaintStatusHistory.objects.create(
                    complaint=updated_complaint,
                    previous_status=prev_status,
                    new_status=new_status,
                    changed_by=request.user,
                    remarks=status_notes or f"Status updated by grievance administrator {request.user.username}.",
                    is_internal_only=False
                )

            messages.success(request, f"Complaint {complaint.complaint_number} updated successfully.")
            return redirect('grievances:admin_detail', complaint_number=complaint.complaint_number)
    else:
        form = AdminComplaintReviewForm(instance=complaint)

    # Eligible staff for assignment: Faculty & Admin users
    eligible_staff = User.objects.filter(
        Q(is_superuser=True) | Q(profile__role__in=['faculty', 'admin'])
    ).distinct()

    return render(request, 'grievances/admin_detail.html', {
        'complaint': complaint,
        'form': form,
        'status_history': status_history,
        'followups': followups,
        'eligible_staff': eligible_staff,
    })


# ==============================================================
# FACULTY / ASSIGNED STAFF VIEW (With Anonymity Masking)
# ==============================================================

@login_required
def faculty_assigned_complaints_view(request):
    """
    Assigned Operational Staff View:
    - Displays grievances assigned to this user
    - Enforces student anonymity when is_anonymous_to_assigned_staff is True!
    """
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    if not (request.user.is_superuser or user_role in ['faculty', 'admin']):
        messages.error(request, "Access restricted to authorized faculty and staff.")
        return redirect('core:home')

    assigned_complaints = Complaint.objects.filter(
        assigned_to=request.user
    ).select_related('category', 'issue_type', 'department').order_by('-created_at')

    return render(request, 'grievances/assigned_complaints.html', {
        'complaints': assigned_complaints
    })


# Helper JSON API for dynamic IssueTypes
def api_issue_types_by_category(request, category_id):
    issues = IssueType.objects.filter(category_id=category_id, is_active=True).values(
        'id', 'name', 'suggested_priority', 'is_safety_related'
    )
    return JsonResponse({'issue_types': list(issues)})
