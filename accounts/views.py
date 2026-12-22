import datetime
from decimal import Decimal
from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from .forms import UserRegistrationForm, UserLoginForm
from .models import UserProfile, FacultyProfile, StudentProfile
from departments.models import Department
from academics.models import (
    Program, Subject, StudentSubjectEnrollment, Attendance,
    Assignment, AssignmentSubmission, StudyMaterial, Timetable,
    Examination, ExamSchedule, Marks
)
from core.models import Notice, AcademicCalendarEvent, Document
from admissions.models import Admission
from grievances.models import Complaint



def role_required(allowed_role):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, "Please log in to access this page.")
                return redirect('accounts:login')

            user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
            if user_role == allowed_role or (request.user.is_superuser and allowed_role == 'admin'):
                return view_func(request, *args, **kwargs)
            else:
                return render(request, 'errors/403.html', {
                    'reason': f"Access Denied: This page is restricted to {allowed_role.capitalize()} accounts only."
                }, status=403)
        return _wrapped_view
    return decorator


def role_required_multi(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, "Please log in to access this page.")
                return redirect('accounts:login')

            user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
            if user_role in allowed_roles or request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            else:
                return render(request, 'errors/403.html', {
                    'reason': "Access Denied: You do not have permission to access the student directory."
                }, status=403)
        return _wrapped_view
    return decorator


def register_view(request):
    if request.user.is_authenticated:
        return redirect_user_dashboard(request.user)

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Account created successfully! You can now log in.")
            return redirect('accounts:login')
        else:
            messages.error(request, "Registration failed. Please correct the highlighted errors.")
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect_user_dashboard(request.user)

    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            username_or_email = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')

            user = None
            if '@' in username_or_email:
                try:
                    user_obj = User.objects.get(email__iexact=username_or_email)
                    user = authenticate(request, username=user_obj.username, password=password)
                except User.DoesNotExist:
                    user = None
            else:
                user = authenticate(request, username=username_or_email, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                return redirect_user_dashboard(user)
            else:
                messages.error(request, "Invalid username/email or password.")
        else:
            messages.error(request, "Please fill in all required fields.")
    else:
        form = UserLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been successfully logged out.")
    return redirect('core:home')


@role_required('student')
def student_dashboard_view(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    student_profile = getattr(request.user, 'student_profile', None)

    enrolled_subjects = []
    attendance_pct = 100.0
    pending_assignments_count = 0
    recent_materials = []
    todays_classes = []

    # Phase 4 Metrics
    cgpa = Decimal('0.00')
    latest_sgpa = Decimal('0.00')
    total_earned_credits = 0
    passed_subjects_count = 0
    failed_subjects_count = 0
    upcoming_exams = []
    latest_results = []

    sgpa_chart_labels = []
    sgpa_chart_data = []
    grade_dist_labels = ['A+', 'A', 'B+', 'B', 'C', 'D', 'F']
    grade_dist_data = [0] * len(grade_dist_labels)

    if student_profile:
        # Enrolled subjects
        enrollments = StudentSubjectEnrollment.objects.filter(student=student_profile, status='Active').select_related('subject')
        enrolled_subjects = [e.subject for e in enrollments]
        enrolled_ids = [s.pk for s in enrolled_subjects]

        # Attendance calculation
        attendance_recs = Attendance.objects.filter(student=student_profile)
        total_cls = attendance_recs.count()
        if total_cls > 0:
            present_cnt = attendance_recs.filter(status='Present').count()
            attendance_pct = round((present_cnt / total_cls) * 100, 1)

        # Pending assignments calculation
        all_assignments = Assignment.objects.filter(subject_id__in=enrolled_ids, status='Active')
        submitted_ids = AssignmentSubmission.objects.filter(student=student_profile).values_list('assignment_id', flat=True)
        pending_assignments_count = all_assignments.exclude(id__in=submitted_ids).count()

        # Recent study materials
        recent_materials = StudyMaterial.objects.filter(subject_id__in=enrolled_ids, is_active=True).select_related('subject')[:4]

        # Today's timetable
        today_name = datetime.date.today().strftime('%A')
        if student_profile.program:
            todays_classes = Timetable.objects.filter(
                program=student_profile.program, semester=student_profile.semester, day=today_name
            ).select_related('subject', 'faculty', 'faculty__user').order_by('start_time')

            # Phase 4: Upcoming Exams
            upcoming_exams = Examination.objects.filter(
                program=student_profile.program,
                status__in=['Upcoming', 'Ongoing']
            ).order_by('start_date')[:5]

        # Phase 4: Academic Performance Metrics
        pub_marks = Marks.objects.filter(student=student_profile, status='Published').select_related('subject', 'examination')
        latest_results = pub_marks.order_by('-updated_at')[:5]

        # Passed/Failed counts
        passed_subjects_count = pub_marks.exclude(grade='F').count()
        failed_subjects_count = pub_marks.filter(grade='F').count()

        # Earned credits
        for m in pub_marks.exclude(grade='F'):
            total_earned_credits += m.subject.credits

        # Grade distribution for chart
        for m in pub_marks:
            if m.grade in grade_dist_labels:
                idx = grade_dist_labels.index(m.grade)
                grade_dist_data[idx] += 1

        # Semester-wise SGPA and overall CGPA
        semesters = sorted(list(set(m.subject.semester for m in pub_marks)))
        cgpa_credits = 0
        cgpa_points = Decimal('0.00')

        for sem in semesters:
            s_marks = pub_marks.filter(subject__semester=sem)
            s_credits = 0
            s_points = Decimal('0.00')
            for m in s_marks:
                c = m.subject.credits
                s_credits += c
                s_points += Decimal(str(c)) * Decimal(str(m.grade_point))
                cgpa_credits += c
                cgpa_points += Decimal(str(c)) * Decimal(str(m.grade_point))

            s_sgpa = round(s_points / Decimal(str(s_credits)), 2) if s_credits > 0 else Decimal('0.00')
            sgpa_chart_labels.append(f"Sem {sem}")
            sgpa_chart_data.append(float(s_sgpa))
            latest_sgpa = s_sgpa

        cgpa = round(cgpa_points / Decimal(str(cgpa_credits)), 2) if cgpa_credits > 0 else Decimal('0.00')

    # Phase 5: Student Grievances summary
    today_date = timezone.now().date()
    complaints_stats = {'total': 0, 'pending': 0, 'in_progress': 0, 'resolved': 0}
    pending_complaint_updates = []
    if student_profile:
        c_qs = Complaint.objects.filter(student=student_profile)
        complaints_stats = {
            'total': c_qs.count(),
            'pending': c_qs.filter(status__in=['Submitted', 'Under Review', 'More Information Required']).count(),
            'in_progress': c_qs.filter(status__in=['Assigned', 'In Progress']).count(),
            'resolved': c_qs.filter(status__in=['Resolved', 'Closed']).count(),
        }
        pending_complaint_updates = c_qs.filter(status='More Information Required')

    # Phase 5: Admission status when applicable
    user_admission = Admission.objects.filter(
        Q(user=request.user) | Q(email__iexact=request.user.email)
    ).order_by('-created_at').first()

    # Phase 5: Latest Notices
    latest_notices = Notice.objects.filter(
        is_published=True,
        publication_date__lte=today_date
    ).filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gte=today_date)
    ).order_by('-publication_date')[:4]

    # Phase 5: Upcoming Academic Calendar Events
    upcoming_academic_events = AcademicCalendarEvent.objects.filter(
        is_published=True,
        end_date__gte=today_date
    ).order_by('start_date')[:4]

    context = {
        'user': request.user,
        'profile': user_profile,
        'student_profile': student_profile,
        'enrolled_subjects': enrolled_subjects,
        'attendance_pct': attendance_pct,
        'pending_assignments_count': pending_assignments_count,
        'recent_materials': recent_materials,
        'todays_classes': todays_classes,
        'cgpa': cgpa,
        'latest_sgpa': latest_sgpa,
        'total_earned_credits': total_earned_credits,
        'passed_subjects_count': passed_subjects_count,
        'failed_subjects_count': failed_subjects_count,
        'upcoming_exams': upcoming_exams,
        'latest_results': latest_results,
        'sgpa_chart_labels': sgpa_chart_labels,
        'sgpa_chart_data': sgpa_chart_data,
        'grade_dist_labels': grade_dist_labels,
        'grade_dist_data': grade_dist_data,
        'complaints_stats': complaints_stats,
        'pending_complaint_updates': pending_complaint_updates,
        'user_admission': user_admission,
        'latest_notices': latest_notices,
        'upcoming_academic_events': upcoming_academic_events,
        'role_display': 'Student'
    }
    return render(request, 'dashboards/student.html', context)


@role_required('faculty')
def faculty_dashboard_view(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    faculty_profile = getattr(request.user, 'faculty_profile', None)

    subjects_count = 0
    department_students_count = 0
    pending_evaluations_count = 0
    todays_classes = []

    # Phase 4 Metrics
    assigned_exams_count = 0
    pending_marks_count = 0
    submitted_marks_count = 0
    evaluated_subjects_count = 0

    if faculty_profile:
        assigned_subjects = faculty_profile.subjects.filter(is_active=True)
        subjects_count = assigned_subjects.count()

        if faculty_profile.department:
            department_students_count = StudentProfile.objects.filter(department=faculty_profile.department).count()

        # Pending submissions to evaluate
        fac_assignment_ids = Assignment.objects.filter(faculty=faculty_profile).values_list('id', flat=True)
        pending_evaluations_count = AssignmentSubmission.objects.filter(
            assignment_id__in=fac_assignment_ids, status__in=['Submitted', 'Late']
        ).count()

        # Today's schedule
        today_name = datetime.date.today().strftime('%A')
        todays_classes = Timetable.objects.filter(
            faculty=faculty_profile, day=today_name
        ).select_related('program', 'subject').order_by('start_time')

        # Phase 4 Metrics for Faculty
        assigned_exams_count = Examination.objects.filter(
            program__in=assigned_subjects.values_list('program_id', flat=True)
        ).distinct().count()

        pending_marks_count = Marks.objects.filter(
            subject__in=assigned_subjects, status='Draft'
        ).count()

        submitted_marks_count = Marks.objects.filter(
            subject__in=assigned_subjects, status__in=['Under Review', 'Approved', 'Published']
        ).count()

        evaluated_subjects_count = Subject.objects.filter(
            id__in=assigned_subjects.values_list('id', flat=True),
            marks_records__isnull=False
        ).distinct().count()

    today_date = timezone.now().date()
    # Phase 5: Relevant Notices for Faculty
    latest_notices = Notice.objects.filter(
        is_published=True,
        publication_date__lte=today_date
    ).filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gte=today_date)
    ).order_by('-publication_date')[:4]

    # Phase 5: Academic Calendar Events
    upcoming_academic_events = AcademicCalendarEvent.objects.filter(
        is_published=True,
        end_date__gte=today_date
    ).order_by('start_date')[:4]

    # Phase 5: Assigned Grievances
    assigned_complaints = Complaint.objects.filter(
        assigned_to=request.user,
        status__in=['Assigned', 'In Progress']
    ).select_related('category', 'issue_type')
    assigned_complaints_count = assigned_complaints.count()

    context = {
        'user': request.user,
        'profile': user_profile,
        'faculty_profile': faculty_profile,
        'subjects_count': subjects_count,
        'department_students_count': department_students_count,
        'pending_evaluations_count': pending_evaluations_count,
        'todays_classes': todays_classes,
        'assigned_exams_count': assigned_exams_count,
        'pending_marks_count': pending_marks_count,
        'submitted_marks_count': submitted_marks_count,
        'evaluated_subjects_count': evaluated_subjects_count,
        'latest_notices': latest_notices,
        'upcoming_academic_events': upcoming_academic_events,
        'assigned_complaints': assigned_complaints,
        'assigned_complaints_count': assigned_complaints_count,
        'role_display': 'Faculty'
    }
    return render(request, 'dashboards/faculty.html', context)


@login_required
def admin_dashboard_view(request):
    if not (request.user.is_superuser or getattr(getattr(request.user, 'profile', None), 'role', None) == 'admin'):
        return render(request, 'errors/403.html', {'reason': 'Access Denied: System Administrator credentials required.'}, status=403)

    stats = {
        'total_departments': Department.objects.count(),
        'total_programs': Program.objects.count(),
        'total_subjects': Subject.objects.count(),
        'total_students': StudentProfile.objects.count(),
        'total_faculty': FacultyProfile.objects.count(),
        'total_enrollments': StudentSubjectEnrollment.objects.count(),
        'total_attendance_records': Attendance.objects.count(),
        'total_assignments': Assignment.objects.count(),
        'total_materials': StudyMaterial.objects.count(),
        # Phase 4 stats
        'total_examinations': Examination.objects.count(),
        'ongoing_examinations': Examination.objects.filter(status='Ongoing').count(),
        'completed_examinations': Examination.objects.filter(status='Completed').count(),
        'pending_result_approvals': Marks.objects.filter(status='Under Review').count(),
        'published_results_count': Marks.objects.filter(status='Published').count(),
        'average_student_performance': round(Marks.objects.filter(status='Published').aggregate(a=Avg('total_marks'))['a'] or 0.0, 1),
        # Phase 5 stats
        'total_admissions': Admission.objects.count(),
        'pending_admissions': Admission.objects.filter(status__in=['Submitted', 'Under Review']).count(),
        'approved_admissions': Admission.objects.filter(status='Approved').count(),
        'total_grievances': Complaint.objects.count(),
        'new_grievances': Complaint.objects.filter(status='Submitted').count(),
        'under_review_complaints': Complaint.objects.filter(status='Under Review').count(),
        'unassigned_complaints': Complaint.objects.filter(assigned_to__isnull=True).exclude(status__in=['Resolved', 'Closed', 'Rejected']).count(),
        'resolved_grievances': Complaint.objects.filter(status__in=['Resolved', 'Closed']).count(),
        'safety_flagged_grievances': Complaint.objects.filter(is_safety_flagged=True).count(),
        'total_notices': Notice.objects.count(),
        'total_documents': Document.objects.count(),
    }

    recent_students = StudentProfile.objects.select_related('user', 'department', 'program')[:5]
    recent_faculty = FacultyProfile.objects.select_related('user', 'department')[:5]
    recent_admissions = Admission.objects.select_related('program', 'department').order_by('-created_at')[:5]
    recent_complaints = Complaint.objects.select_related('category', 'issue_type', 'student__user').order_by('-created_at')[:5]
    
    today_date = timezone.now().date()
    upcoming_deadlines = AcademicCalendarEvent.objects.filter(
        is_published=True,
        end_date__gte=today_date
    ).order_by('start_date')[:5]

    return render(request, 'dashboards/admin.html', {
        'stats': stats,
        'recent_students': recent_students,
        'recent_faculty': recent_faculty,
        'recent_admissions': recent_admissions,
        'recent_complaints': recent_complaints,
        'upcoming_deadlines': upcoming_deadlines,
    })


def faculty_directory_view(request):
    query = request.GET.get('q', '').strip()
    dept_id = request.GET.get('department', '').strip()

    faculty_list = FacultyProfile.objects.filter(is_active=True).select_related('user', 'department')

    if query:
        faculty_list = faculty_list.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(user__username__icontains=query) |
            Q(designation__icontains=query) |
            Q(specialization__icontains=query)
        )

    if dept_id:
        faculty_list = faculty_list.filter(department_id=dept_id)

    paginator = Paginator(faculty_list, 8)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    departments = Department.objects.filter(is_active=True)

    return render(request, 'accounts/faculty_directory.html', {
        'page_obj': page_obj,
        'departments': departments,
        'selected_department': dept_id,
        'query': query
    })


def faculty_detail_view(request, pk):
    faculty = get_object_or_404(FacultyProfile.objects.select_related('user', 'department'), pk=pk, is_active=True)
    subjects = faculty.subjects.filter(is_active=True).select_related('program')

    return render(request, 'accounts/faculty_detail.html', {
        'faculty': faculty,
        'subjects': subjects
    })


@role_required_multi(['faculty', 'admin'])
def student_directory_view(request):
    query = request.GET.get('q', '').strip()
    dept_id = request.GET.get('department', '').strip()
    prog_id = request.GET.get('program', '').strip()
    semester = request.GET.get('semester', '').strip()

    students = StudentProfile.objects.select_related('user', 'department', 'program')

    if query:
        students = students.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(student_id__icontains=query) |
            Q(user__email__icontains=query)
        )

    if dept_id:
        students = students.filter(department_id=dept_id)

    if prog_id:
        students = students.filter(program_id=prog_id)

    if semester:
        students = students.filter(semester=semester)

    paginator = Paginator(students, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    departments = Department.objects.filter(is_active=True)
    programs = Program.objects.filter(is_active=True)

    return render(request, 'accounts/student_directory.html', {
        'page_obj': page_obj,
        'departments': departments,
        'programs': programs,
        'selected_department': dept_id,
        'selected_program': prog_id,
        'selected_semester': semester,
        'query': query
    })


@login_required
def academic_profile_view(request):
    user = request.user
    role = getattr(getattr(user, 'profile', None), 'role', 'student')
    student_profile = getattr(user, 'student_profile', None)
    faculty_profile = getattr(user, 'faculty_profile', None)

    enrolled_subjects = []
    attendance_pct = 100.0
    pending_assignments = 0

    if student_profile:
        enrollments = StudentSubjectEnrollment.objects.filter(student=student_profile, status='Active').select_related('subject')
        enrolled_subjects = [e.subject for e in enrollments]
        recs = Attendance.objects.filter(student=student_profile)
        if recs.count() > 0:
            attendance_pct = round((recs.filter(status='Present').count() / recs.count()) * 100, 1)

    return render(request, 'accounts/academic_profile.html', {
        'user': user,
        'role': role,
        'student_profile': student_profile,
        'faculty_profile': faculty_profile,
        'enrolled_subjects': enrolled_subjects,
        'attendance_pct': attendance_pct
    })


def redirect_user_dashboard(user):
    if user.is_superuser:
        return redirect('accounts:admin_dashboard')
    
    role = getattr(getattr(user, 'profile', None), 'role', 'student')
    if role == 'student':
        return redirect('accounts:student_dashboard')
    elif role == 'faculty':
        return redirect('accounts:faculty_dashboard')
    elif role == 'admin':
        return redirect('accounts:admin_dashboard')
    else:
        return redirect('core:home')
