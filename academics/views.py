import datetime
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg, Max, Min, Sum
from django.utils import timezone
from .models import (
    Program, Subject, StudentSubjectEnrollment, Attendance,
    Assignment, AssignmentSubmission, StudyMaterial, Timetable,
    Examination, ExamSchedule, Marks, calculate_grade_and_point
)
from .forms import (
    AssignmentForm, AssignmentSubmissionForm, EvaluationForm, StudyMaterialForm,
    ExaminationForm, ExamScheduleForm, MarksEntryForm
)
from .models import Scholarship, ScholarshipApplication
from accounts.views import role_required, role_required_multi
# Scholarship list view for students
@role_required('student')
def scholarship_list_view(request):
    scholarships = Scholarship.objects.filter(is_active=True).order_by('-opening_date')
    return render(request, 'scholarships/list.html', {'scholarships': scholarships})

# Scholarship detail view and application submission (offline documents)
@role_required('student')
def scholarship_detail_view(request, pk):
    scholarship = get_object_or_404(Scholarship, pk=pk)
    today = timezone.now().date()
    can_apply = scholarship.is_active and scholarship.opening_date <= today <= scholarship.closing_date
    student_profile = getattr(request.user, 'student_profile', None)
    already_applied = False
    if student_profile:
        already_applied = ScholarshipApplication.objects.filter(scholarship=scholarship, student=student_profile).exists()
        if request.method == 'POST':
            if already_applied:
                messages.error(request, "already applied")
                return redirect('academics:scholarship_detail', pk=pk)
            if can_apply and student_profile:
                ScholarshipApplication.objects.create(
                    scholarship=scholarship,
                    student=student_profile,
                    status='Pending'
                )
                messages.success(request, "Your application has been recorded. Remember to submit required documents offline.")
                return redirect('academics:scholarship_detail', pk=pk)
            else:
                messages.error(request, "cannot apply")
                return redirect('academics:scholarship_detail', pk=pk)


    context = {
        'scholarship': scholarship,
        'can_apply': can_apply and not already_applied,
        'already_applied': already_applied,
    }
    return render(request, 'scholarships/detail.html', context)

@role_required('admin')
def admin_scholarship_application_list(request):
    """Admin view to list and manage scholarship applications.
    Supports filtering by status and searching by student or scholarship name.
    Allows updating the status via POST.
    """
    if request.method == 'POST':
        app_id = request.POST.get('application_id')
        new_status = request.POST.get('status')
        if app_id and new_status:
            application = get_object_or_404(ScholarshipApplication, pk=app_id)
            if new_status in dict(ScholarshipApplication.STATUS_CHOICES):
                application.status = new_status
                application.save()
                messages.success(request, f"Application status updated to '{new_status}'.")
            else:
                messages.error(request, "Invalid status selected.")
        else:
            messages.error(request, "Missing application ID or status.")
        return redirect('academics:admin_scholarship_applications')

    status_filter = request.GET.get('status')
    search_query = request.GET.get('q', '').strip()
    applications = ScholarshipApplication.objects.select_related('student__user', 'scholarship')
    if status_filter:
        applications = applications.filter(status=status_filter)
    if search_query:
        applications = applications.filter(
            Q(student__user__first_name__icontains=search_query) |
            Q(student__user__last_name__icontains=search_query) |
            Q(scholarship__name__icontains=search_query)
        )
    applications = applications.order_by('-applied_at')
    context = {
        'applications': applications,
        'status_choices': ScholarshipApplication.STATUS_CHOICES,
        'current_status': status_filter or '',
        'search_query': search_query,
    }
    return render(request, 'scholarships/admin_applications.html', context)

# Student's own scholarship applications list
@role_required('student')
def my_scholarship_applications_view(request):
    student_profile = getattr(request.user, 'student_profile', None)
    applications = ScholarshipApplication.objects.filter(student=student_profile).select_related('scholarship') if student_profile else []
    return render(request, 'scholarships/my_applications.html', {'applications': applications})

from departments.models import Department
from accounts.models import FacultyProfile, StudentProfile
from accounts.views import role_required, role_required_multi
from departments.models import Department
from accounts.models import FacultyProfile, StudentProfile
from accounts.views import role_required, role_required_multi



# ==========================================
# PHASE 2: PROGRAM & SUBJECT CATALOG VIEWS
# ==========================================

def program_list_view(request):
    query = request.GET.get('q', '').strip()
    dept_id = request.GET.get('department', '').strip()
    degree_type = request.GET.get('degree', '').strip()

    programs = Program.objects.filter(is_active=True).select_related('department')

    if query:
        programs = programs.filter(
            Q(name__icontains=query) | Q(code__icontains=query) | Q(description__icontains=query)
        )

    if dept_id:
        programs = programs.filter(department_id=dept_id)

    if degree_type:
        programs = programs.filter(degree_type=degree_type)

    paginator = Paginator(programs, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    departments = Department.objects.filter(is_active=True)

    return render(request, 'academics/program_list.html', {
        'page_obj': page_obj,
        'departments': departments,
        'selected_department': dept_id,
        'selected_degree': degree_type,
        'query': query,
        'degree_choices': Program.DEGREE_CHOICES
    })


def program_detail_view(request, pk):
    program = get_object_or_404(Program, pk=pk, is_active=True)
    subjects = program.subjects.filter(is_active=True).order_by('semester', 'code')

    subjects_by_semester = {}
    for subject in subjects:
        sem = subject.semester
        if sem not in subjects_by_semester:
            subjects_by_semester[sem] = []
        subjects_by_semester[sem].append(subject)

    faculty_members = program.department.faculty_members.filter(is_active=True).select_related('user')

    return render(request, 'academics/program_detail.html', {
        'program': program,
        'subjects_by_semester': sorted(subjects_by_semester.items()),
        'total_subjects': subjects.count(),
        'faculty_members': faculty_members
    })


def subject_list_view(request):
    query = request.GET.get('q', '').strip()
    program_id = request.GET.get('program', '').strip()
    semester = request.GET.get('semester', '').strip()

    subjects = Subject.objects.filter(is_active=True).select_related('program', 'program__department')

    if query:
        subjects = subjects.filter(
            Q(name__icontains=query) | Q(code__icontains=query)
        )

    if program_id:
        subjects = subjects.filter(program_id=program_id)

    if semester:
        subjects = subjects.filter(semester=semester)

    paginator = Paginator(subjects, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    programs = Program.objects.filter(is_active=True)

    return render(request, 'academics/subject_list.html', {
        'page_obj': page_obj,
        'programs': programs,
        'selected_program': program_id,
        'selected_semester': semester,
        'query': query
    })


# ==========================================
# PHASE 3: ATTENDANCE MODULE VIEWS
# ==========================================

@role_required('faculty')
def mark_attendance_view(request):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.error(request, "Faculty profile required to mark attendance.")
        return redirect('accounts:faculty_dashboard')

    assigned_subjects = faculty_profile.subjects.filter(is_active=True)
    if not assigned_subjects.exists() and faculty_profile.department:
        assigned_subjects = Subject.objects.filter(program__department=faculty_profile.department, is_active=True)

    selected_subject_id = request.GET.get('subject', '').strip()
    selected_date_str = request.GET.get('date', '').strip()

    if not selected_date_str:
        selected_date = datetime.date.today()
        selected_date_str = selected_date.strftime('%Y-%m-%d')
    else:
        try:
            selected_date = datetime.datetime.strptime(selected_date_str, '%Y-%m-%d').date()
        except ValueError:
            selected_date = datetime.date.today()

    selected_subject = None
    enrolled_students = []
    existing_attendance = {}

    if selected_subject_id:
        selected_subject = get_object_or_404(assigned_subjects, pk=selected_subject_id)
        enrollments = StudentSubjectEnrollment.objects.filter(
            subject=selected_subject, status='Active'
        ).select_related('student', 'student__user')
        enrolled_students = [e.student for e in enrollments]

        records = Attendance.objects.filter(subject=selected_subject, date=selected_date)
        for rec in records:
            existing_attendance[rec.student.pk] = rec

    if request.method == 'POST' and selected_subject:
        for student in enrolled_students:
            status_val = request.POST.get(f'status_{student.pk}', 'Present')
            remarks_val = request.POST.get(f'remarks_{student.pk}', '').strip()

            Attendance.objects.update_or_create(
                student=student,
                subject=selected_subject,
                date=selected_date,
                defaults={
                    'faculty': faculty_profile,
                    'status': status_val,
                    'remarks': remarks_val
                }
            )

        messages.success(request, f"Attendance recorded successfully for {selected_subject.code} on {selected_date.strftime('%d %b %Y')}.")
        return redirect(f"{request.path}?subject={selected_subject.pk}&date={selected_date_str}")

    return render(request, 'academics/attendance_mark.html', {
        'assigned_subjects': assigned_subjects,
        'selected_subject': selected_subject,
        'selected_date_str': selected_date_str,
        'enrolled_students': enrolled_students,
        'existing_attendance': existing_attendance
    })


@role_required('student')
def student_attendance_view(request):
    student_profile = getattr(request.user, 'student_profile', None)
    if not student_profile:
        messages.error(request, "Student profile required to view attendance.")
        return redirect('accounts:student_dashboard')

    enrollments = StudentSubjectEnrollment.objects.filter(
        student=student_profile, status='Active'
    ).select_related('subject')

    subject_stats = []
    total_classes_all = 0
    total_present_all = 0

    for enr in enrollments:
        records = Attendance.objects.filter(student=student_profile, subject=enr.subject)
        total_classes = records.count()
        present_count = records.filter(status='Present').count()
        absent_count = records.filter(status='Absent').count()
        late_count = records.filter(status='Late').count()

        percentage = round((present_count / total_classes * 100), 1) if total_classes > 0 else 100.0

        total_classes_all += total_classes
        total_present_all += present_count

        subject_stats.append({
            'subject': enr.subject,
            'total_classes': total_classes,
            'present': present_count,
            'absent': absent_count,
            'late': late_count,
            'percentage': percentage,
            'is_good': percentage >= 75.0
        })

    overall_percentage = round((total_present_all / total_classes_all * 100), 1) if total_classes_all > 0 else 100.0

    return render(request, 'academics/student_attendance.html', {
        'student_profile': student_profile,
        'subject_stats': subject_stats,
        'overall_percentage': overall_percentage,
        'total_classes_all': total_classes_all
    })


# ==========================================
# PHASE 3: ASSIGNMENT MODULE VIEWS
# ==========================================

@role_required('faculty')
def faculty_assignment_list_view(request):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.error(request, "Faculty profile required to view assignments.")
        return redirect('accounts:faculty_dashboard')

    assignments = Assignment.objects.filter(faculty=faculty_profile).select_related('subject').annotate(
        submission_count=Count('submissions')
    )
    return render(request, 'academics/assignment_list_faculty.html', {'assignments': assignments})


@role_required('faculty')
def create_assignment_view(request):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.error(request, "Faculty profile required to create assignment.")
        return redirect('accounts:faculty_dashboard')

    assigned_subjects = faculty_profile.subjects.filter(is_active=True)
    if not assigned_subjects.exists() and faculty_profile.department:
        assigned_subjects = Subject.objects.filter(program__department=faculty_profile.department, is_active=True)

    if request.method == 'POST':
        form = AssignmentForm(request.POST, request.FILES, faculty_subjects=assigned_subjects)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.faculty = faculty_profile
            assignment.save()
            messages.success(request, f"Assignment '{assignment.title}' published successfully.")
            return redirect('academics:faculty_assignment_list')
        else:
            messages.error(request, "Failed to create assignment. Please correct errors below.")
    else:
        form = AssignmentForm(faculty_subjects=assigned_subjects)

    return render(request, 'academics/assignment_create.html', {'form': form})


@role_required('student')
def student_assignment_list_view(request):
    student_profile = getattr(request.user, 'student_profile', None)
    if not student_profile:
        messages.error(request, "Student profile required to view assignments.")
        return redirect('accounts:student_dashboard')

    enrolled_subject_ids = StudentSubjectEnrollment.objects.filter(
        student=student_profile, status='Active'
    ).values_list('subject_id', flat=True)

    assignments = Assignment.objects.filter(subject_id__in=enrolled_subject_ids).select_related('subject', 'faculty', 'faculty__user')

    submissions_map = {}
    for sub in AssignmentSubmission.objects.filter(student=student_profile):
        submissions_map[sub.assignment_id] = sub

    assignment_items = []
    now = timezone.now()

    for item in assignments:
        sub = submissions_map.get(item.pk)
        is_overdue = item.deadline < now and not sub
        assignment_items.append({
            'assignment': item,
            'submission': sub,
            'is_overdue': is_overdue
        })

    return render(request, 'academics/assignment_list_student.html', {'assignment_items': assignment_items})


@role_required('student')
def submit_assignment_view(request, pk):
    student_profile = getattr(request.user, 'student_profile', None)
    if not student_profile:
        messages.error(request, "Student profile required to submit assignments.")
        return redirect('accounts:student_dashboard')

    assignment = get_object_or_404(Assignment, pk=pk)

    if not StudentSubjectEnrollment.objects.filter(student=student_profile, subject=assignment.subject, status='Active').exists():
        messages.error(request, "You are not enrolled in the subject for this assignment.")
        return redirect('academics:student_assignment_list')

    submission = AssignmentSubmission.objects.filter(assignment=assignment, student=student_profile).first()

    if request.method == 'POST':
        form = AssignmentSubmissionForm(request.POST, request.FILES, instance=submission)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.assignment = assignment
            sub.student = student_profile

            if timezone.now() > assignment.deadline:
                sub.status = 'Late'
            else:
                sub.status = 'Submitted'

            sub.save()
            messages.success(request, "Assignment submitted successfully!")
            return redirect('academics:student_assignment_list')
        else:
            messages.error(request, "Failed to submit assignment. Please check the uploaded file.")
    else:
        form = AssignmentSubmissionForm(instance=submission)

    return render(request, 'academics/assignment_submit.html', {
        'assignment': assignment,
        'submission': submission,
        'form': form
    })


@role_required('faculty')
def faculty_evaluate_submission_view(request, pk):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.error(request, "Faculty profile required to grade submissions.")
        return redirect('accounts:faculty_dashboard')

    assignment = get_object_or_404(Assignment, pk=pk, faculty=faculty_profile)
    submissions = assignment.submissions.select_related('student', 'student__user')

    sub_id = request.GET.get('sub_id')
    selected_submission = None
    eval_form = None

    if sub_id:
        selected_submission = get_object_or_404(submissions, pk=sub_id)
        if request.method == 'POST':
            eval_form = EvaluationForm(request.POST, instance=selected_submission)
            if eval_form.is_valid():
                sub_obj = eval_form.save(commit=False)
                sub_obj.status = 'Evaluated'
                sub_obj.save()
                messages.success(request, f"Marks and feedback saved for {selected_submission.student.user.get_full_name()}.")
                return redirect(f"{request.path}?sub_id={selected_submission.pk}")
        else:
            eval_form = EvaluationForm(instance=selected_submission)

    return render(request, 'academics/assignment_evaluate.html', {
        'assignment': assignment,
        'submissions': submissions,
        'selected_submission': selected_submission,
        'eval_form': eval_form
    })


# ==========================================
# PHASE 3: STUDY MATERIAL MODULE VIEWS
# ==========================================

@role_required('student')
def student_material_list_view(request):
    student_profile = getattr(request.user, 'student_profile', None)
    if not student_profile:
        messages.error(request, "Student profile required to view study materials.")
        return redirect('accounts:student_dashboard')

    enrolled_subject_ids = StudentSubjectEnrollment.objects.filter(
        student=student_profile, status='Active'
    ).values_list('subject_id', flat=True)

    query = request.GET.get('q', '').strip()
    material_type = request.GET.get('type', '').strip()
    subject_id = request.GET.get('subject', '').strip()

    materials = StudyMaterial.objects.filter(
        subject_id__in=enrolled_subject_ids, is_active=True
    ).select_related('subject', 'faculty', 'faculty__user')

    if query:
        materials = materials.filter(Q(title__icontains=query) | Q(description__icontains=query))

    if material_type:
        materials = materials.filter(material_type=material_type)

    if subject_id:
        materials = materials.filter(subject_id=subject_id)

    paginator = Paginator(materials, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    enrolled_subjects = Subject.objects.filter(id__in=enrolled_subject_ids)

    return render(request, 'academics/material_list_student.html', {
        'page_obj': page_obj,
        'enrolled_subjects': enrolled_subjects,
        'selected_type': material_type,
        'selected_subject': subject_id,
        'query': query,
        'type_choices': StudyMaterial.TYPE_CHOICES
    })


@role_required('faculty')
def faculty_material_list_view(request):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.error(request, "Faculty profile required to view materials.")
        return redirect('accounts:faculty_dashboard')

    materials = StudyMaterial.objects.filter(faculty=faculty_profile).select_related('subject')
    return render(request, 'academics/material_list_faculty.html', {'materials': materials})


@role_required('faculty')
def upload_material_view(request):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.error(request, "Faculty profile required to upload materials.")
        return redirect('accounts:faculty_dashboard')

    assigned_subjects = faculty_profile.subjects.filter(is_active=True)
    if not assigned_subjects.exists() and faculty_profile.department:
        assigned_subjects = Subject.objects.filter(program__department=faculty_profile.department, is_active=True)

    if request.method == 'POST':
        form = StudyMaterialForm(request.POST, request.FILES, faculty_subjects=assigned_subjects)
        if form.is_valid():
            mat = form.save(commit=False)
            mat.faculty = faculty_profile
            mat.save()
            messages.success(request, f"Study resource '{mat.title}' uploaded successfully.")
            return redirect('academics:faculty_material_list')
        else:
            messages.error(request, "Failed to upload study material. Please check file format and size.")
    else:
        form = StudyMaterialForm(faculty_subjects=assigned_subjects)

    return render(request, 'academics/material_upload_faculty.html', {'form': form})


# ==========================================
# PHASE 3: TIMETABLE MODULE VIEWS
# ==========================================

@role_required('student')
def student_timetable_view(request):
    student_profile = getattr(request.user, 'student_profile', None)
    if not student_profile:
        messages.warning(request, "Student profile required to view timetable.")
        return redirect('accounts:student_dashboard')

    if not student_profile.program:
        messages.warning(request, "Please contact administration to assign your program and semester.")
        return redirect('accounts:student_dashboard')

    entries = Timetable.objects.filter(
        program=student_profile.program, semester=student_profile.semester
    ).select_related('subject', 'faculty', 'faculty__user').order_by('day', 'start_time')

    timetable_by_day = {'Monday': [], 'Tuesday': [], 'Wednesday': [], 'Thursday': [], 'Friday': [], 'Saturday': []}
    for item in entries:
        if item.day in timetable_by_day:
            timetable_by_day[item.day].append(item)

    return render(request, 'academics/timetable_student.html', {
        'student_profile': student_profile,
        'timetable_by_day': timetable_by_day
    })


@role_required('faculty')
def faculty_timetable_view(request):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.warning(request, "Faculty profile required to view timetable.")
        return redirect('accounts:faculty_dashboard')

    entries = Timetable.objects.filter(
        faculty=faculty_profile
    ).select_related('program', 'subject').order_by('day', 'start_time')

    timetable_by_day = {'Monday': [], 'Tuesday': [], 'Wednesday': [], 'Thursday': [], 'Friday': [], 'Saturday': []}
    for item in entries:
        if item.day in timetable_by_day:
            timetable_by_day[item.day].append(item)

    today_name = datetime.date.today().strftime('%A')
    todays_classes = timetable_by_day.get(today_name, [])

    return render(request, 'academics/timetable_faculty.html', {
        'faculty_profile': faculty_profile,
        'timetable_by_day': timetable_by_day,
        'today_name': today_name,
        'todays_classes': todays_classes
    })


# ==========================================
# PHASE 4: EXAMINATIONS & RESULTS VIEWS
# ==========================================

@role_required('student')
def student_examinations_view(request):
    student_profile = getattr(request.user, 'student_profile', None)
    if not student_profile:
        messages.warning(request, "Student profile not found.")
        return redirect('accounts:student_dashboard')

    enrolled_subject_ids = StudentSubjectEnrollment.objects.filter(
        student=student_profile, status='Active'
    ).values_list('subject_id', flat=True)

    examinations = Examination.objects.filter(
        program=student_profile.program
    ).order_by('-start_date')

    upcoming_exams = examinations.filter(status='Upcoming')
    ongoing_exams = examinations.filter(status='Ongoing')
    completed_exams = examinations.filter(status__in=['Completed', 'Results Published'])

    schedules = ExamSchedule.objects.filter(
        examination__in=examinations,
        subject_id__in=enrolled_subject_ids
    ).select_related('examination', 'subject').order_by('exam_date', 'start_time')

    today = datetime.date.today()

    return render(request, 'academics/student_examinations.html', {
        'student_profile': student_profile,
        'upcoming_exams': upcoming_exams,
        'ongoing_exams': ongoing_exams,
        'completed_exams': completed_exams,
        'schedules': schedules,
        'today': today,
    })


@role_required('student')
def student_results_view(request):
    student_profile = getattr(request.user, 'student_profile', None)
    if not student_profile:
        messages.warning(request, "Student profile not found.")
        return redirect('accounts:student_dashboard')

    published_marks = Marks.objects.filter(
        student=student_profile,
        status='Published'
    ).select_related('subject', 'examination', 'examination__program').order_by('subject__semester', 'subject__code')

    available_semesters = sorted(list(set(m.subject.semester for m in published_marks)))

    selected_sem = request.GET.get('semester')
    if selected_sem:
        try:
            selected_sem = int(selected_sem)
        except ValueError:
            selected_sem = available_semesters[-1] if available_semesters else student_profile.semester
    else:
        selected_sem = available_semesters[-1] if available_semesters else student_profile.semester

    sem_marks = published_marks.filter(subject__semester=selected_sem)

    sem_total_credits = 0
    sem_earned_points = Decimal('0.00')
    passed_subjects_sem = 0
    failed_subjects_sem = 0

    for m in sem_marks:
        credits = m.subject.credits
        sem_total_credits += credits
        sem_earned_points += Decimal(str(credits)) * Decimal(str(m.grade_point))
        if m.grade != 'F':
            passed_subjects_sem += 1
        else:
            failed_subjects_sem += 1

    sgpa = round(sem_earned_points / Decimal(str(sem_total_credits)), 2) if sem_total_credits > 0 else Decimal('0.00')

    cgpa_total_credits = 0
    cgpa_earned_points = Decimal('0.00')
    total_passed_overall = 0
    total_failed_overall = 0
    total_earned_credits_overall = 0

    semester_performance = []
    for sem in available_semesters:
        s_marks = published_marks.filter(subject__semester=sem)
        s_credits = 0
        s_points = Decimal('0.00')
        s_passed = 0
        s_failed = 0
        for m in s_marks:
            c = m.subject.credits
            s_credits += c
            s_points += Decimal(str(c)) * Decimal(str(m.grade_point))
            cgpa_total_credits += c
            cgpa_earned_points += Decimal(str(c)) * Decimal(str(m.grade_point))
            if m.grade != 'F':
                s_passed += 1
                total_passed_overall += 1
                total_earned_credits_overall += c
            else:
                s_failed += 1
                total_failed_overall += 1

        s_sgpa = round(s_points / Decimal(str(s_credits)), 2) if s_credits > 0 else Decimal('0.00')
        semester_performance.append({
            'semester': sem,
            'credits': s_credits,
            'sgpa': s_sgpa,
            'passed': s_passed,
            'failed': s_failed,
        })

    cgpa = round(cgpa_earned_points / Decimal(str(cgpa_total_credits)), 2) if cgpa_total_credits > 0 else Decimal('0.00')

    return render(request, 'academics/student_results.html', {
        'student_profile': student_profile,
        'published_marks': sem_marks,
        'available_semesters': available_semesters,
        'selected_semester': selected_sem,
        'sgpa': sgpa,
        'cgpa': cgpa,
        'total_earned_credits_overall': total_earned_credits_overall,
        'total_passed_overall': total_passed_overall,
        'total_failed_overall': total_failed_overall,
        'semester_performance': semester_performance,
    })


@login_required
def printable_result_view(request, examination_id):
    examination = get_object_or_404(Examination, pk=examination_id)
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)

    student_profile = None
    if user_role == 'student':
        student_profile = getattr(request.user, 'student_profile', None)
    else:
        student_id = request.GET.get('student_id')
        if student_id:
            student_profile = get_object_or_404(StudentProfile, id=student_id)
        else:
            messages.warning(request, "Student ID parameter missing.")
            return redirect('accounts:student_directory')

    if not student_profile:
        messages.error(request, "Student profile not found.")
        return redirect('core:home')

    marks_qs = Marks.objects.filter(
        student=student_profile,
        examination=examination
    ).select_related('subject')

    if user_role == 'student':
        marks_qs = marks_qs.filter(status='Published')

    if not marks_qs.exists() and user_role == 'student':
        messages.warning(request, "Result for this examination is not published yet.")
        return redirect('academics:student_results')

    total_credits = 0
    earned_points = Decimal('0.00')
    for m in marks_qs:
        total_credits += m.subject.credits
        earned_points += Decimal(str(m.subject.credits)) * Decimal(str(m.grade_point))

    sgpa = round(earned_points / Decimal(str(total_credits)), 2) if total_credits > 0 else Decimal('0.00')

    all_pub_marks = Marks.objects.filter(student=student_profile, status='Published').select_related('subject')
    all_credits = 0
    all_points = Decimal('0.00')
    for m in all_pub_marks:
        all_credits += m.subject.credits
        all_points += Decimal(str(m.subject.credits)) * Decimal(str(m.grade_point))
    cgpa = round(all_points / Decimal(str(all_credits)), 2) if all_credits > 0 else Decimal('0.00')

    return render(request, 'academics/printable_result.html', {
        'student_profile': student_profile,
        'examination': examination,
        'marks_records': marks_qs,
        'sgpa': sgpa,
        'cgpa': cgpa,
        'print_date': datetime.date.today(),
    })


@role_required('faculty')
def faculty_marks_list_view(request):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    if not faculty_profile:
        messages.warning(request, "Faculty profile required.")
        return redirect('accounts:faculty_dashboard')

    assigned_subjects = faculty_profile.subjects.filter(is_active=True).select_related('program')

    examinations = Examination.objects.filter(
        program__in=assigned_subjects.values_list('program_id', flat=True)
    ).order_by('-start_date')

    subject_exam_assignments = []
    for subject in assigned_subjects:
        sub_exams = examinations.filter(semester=subject.semester, program=subject.program)
        for exam in sub_exams:
            marks_count = Marks.objects.filter(examination=exam, subject=subject).count()
            published_count = Marks.objects.filter(examination=exam, subject=subject, status='Published').count()
            review_count = Marks.objects.filter(examination=exam, subject=subject, status='Under Review').count()
            draft_count = Marks.objects.filter(examination=exam, subject=subject, status='Draft').count()
            enrolled_count = StudentSubjectEnrollment.objects.filter(subject=subject, status='Active').count()

            if published_count > 0:
                eval_status = 'Published'
            elif review_count > 0:
                eval_status = 'Under Review'
            elif draft_count > 0:
                eval_status = 'Draft'
            else:
                eval_status = 'Not Started'

            subject_exam_assignments.append({
                'subject': subject,
                'examination': exam,
                'enrolled_count': enrolled_count,
                'marks_entered': marks_count,
                'eval_status': eval_status,
            })

    return render(request, 'academics/faculty_marks_list.html', {
        'faculty_profile': faculty_profile,
        'subject_exam_assignments': subject_exam_assignments,
    })


@role_required('faculty')
def faculty_marks_entry_view(request, examination_id, subject_id):
    faculty_profile = getattr(request.user, 'faculty_profile', None)
    examination = get_object_or_404(Examination, pk=examination_id)
    subject = get_object_or_404(Subject, pk=subject_id)

    if not faculty_profile or subject not in faculty_profile.subjects.all():
        messages.error(request, "Unauthorized Access: You are not assigned to manage marks for this subject.")
        return render(request, 'errors/403.html', {'reason': "You are not assigned to teach or evaluate this subject."}, status=403)

    enrolled_students = StudentSubjectEnrollment.objects.filter(
        subject=subject, status='Active'
    ).select_related('student', 'student__user').order_by('student__student_id')

    if request.method == 'POST':
        action = request.POST.get('action', 'save_draft')
        new_status = 'Under Review' if action == 'submit_review' else 'Draft'

        saved_count = 0
        error_count = 0

        for enrollment in enrolled_students:
            student = enrollment.student
            std_id = student.id

            internal = request.POST.get(f'internal_{std_id}', '0').strip()
            external = request.POST.get(f'external_{std_id}', '0').strip()
            practical = request.POST.get(f'practical_{std_id}', '0').strip()
            max_marks = request.POST.get(f'max_marks_{std_id}', '100').strip()
            remarks = request.POST.get(f'remarks_{std_id}', '').strip()

            try:
                internal_val = Decimal(internal) if internal else Decimal('0.00')
                external_val = Decimal(external) if external else Decimal('0.00')
                practical_val = Decimal(practical) if practical else Decimal('0.00')
                max_val = Decimal(max_marks) if max_marks else Decimal('100.00')

                if internal_val < 0 or external_val < 0 or practical_val < 0 or max_val <= 0:
                    error_count += 1
                    continue

                if (internal_val + external_val + practical_val) > max_val:
                    error_count += 1
                    continue

                marks_obj, created = Marks.objects.get_or_create(
                    student=student,
                    examination=examination,
                    subject=subject,
                    defaults={
                        'internal_marks': internal_val,
                        'external_marks': external_val,
                        'practical_marks': practical_val,
                        'maximum_marks': max_val,
                        'remarks': remarks,
                        'entered_by': request.user,
                        'status': new_status,
                    }
                )

                if not created:
                    if marks_obj.status == 'Published':
                        continue
                    marks_obj.internal_marks = internal_val
                    marks_obj.external_marks = external_val
                    marks_obj.practical_marks = practical_val
                    marks_obj.maximum_marks = max_val
                    marks_obj.remarks = remarks
                    marks_obj.entered_by = request.user
                    marks_obj.status = new_status
                    marks_obj.save()

                saved_count += 1
            except Exception as e:
                error_count += 1

        if error_count > 0:
            messages.warning(request, f"Saved marks for {saved_count} students. {error_count} records had validation errors.")
        else:
            if action == 'submit_review':
                messages.success(request, f"Successfully submitted marks for {saved_count} students for Admin Review.")
            else:
                messages.success(request, f"Successfully saved draft marks for {saved_count} students.")

        return redirect('academics:faculty_marks_entry', examination_id=examination.id, subject_id=subject.id)

    existing_marks = {
        m.student_id: m for m in Marks.objects.filter(examination=examination, subject=subject)
    }

    student_rows = []
    for enrollment in enrolled_students:
        s = enrollment.student
        m = existing_marks.get(s.id)
        student_rows.append({
            'student': s,
            'marks': m,
        })

    return render(request, 'academics/faculty_marks_entry.html', {
        'examination': examination,
        'subject': subject,
        'student_rows': student_rows,
        'existing_marks': existing_marks,
    })


@role_required('admin')
def admin_examinations_view(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    program_id = request.GET.get('program', '').strip()

    examinations = Examination.objects.select_related('program').order_by('-start_date')

    if query:
        examinations = examinations.filter(Q(name__icontains=query) | Q(academic_year__icontains=query))
    if status_filter:
        examinations = examinations.filter(status=status_filter)
    if program_id:
        examinations = examinations.filter(program_id=program_id)

    total_exams = Examination.objects.count()
    ongoing_exams = Examination.objects.filter(status='Ongoing').count()
    completed_exams = Examination.objects.filter(status='Completed').count()
    published_results = Examination.objects.filter(status='Results Published').count()

    programs = Program.objects.filter(is_active=True)

    return render(request, 'academics/admin_examinations.html', {
        'examinations': examinations,
        'total_exams': total_exams,
        'ongoing_exams': ongoing_exams,
        'completed_exams': completed_exams,
        'published_results': published_results,
        'programs': programs,
        'status_filter': status_filter,
        'selected_program': program_id,
        'query': query,
    })


@role_required('admin')
def admin_examination_create_view(request, pk=None):
    examination = None
    if pk:
        examination = get_object_or_404(Examination, pk=pk)

    if request.method == 'POST':
        form = ExaminationForm(request.POST, instance=examination)
        if form.is_valid():
            exam = form.save()
            messages.success(request, f"Examination '{exam.name}' saved successfully.")
            return redirect('academics:admin_examinations')
    else:
        form = ExaminationForm(instance=examination)

    return render(request, 'academics/admin_examination_form.html', {
        'form': form,
        'examination': examination,
    })


@role_required('admin')
def admin_exam_schedule_view(request, examination_id):
    examination = get_object_or_404(Examination, pk=examination_id)
    schedules = ExamSchedule.objects.filter(examination=examination).select_related('subject').order_by('exam_date', 'start_time')

    if request.method == 'POST':
        form = ExamScheduleForm(request.POST, program=examination.program, semester=examination.semester)
        if form.is_valid():
            sched = form.save(commit=False)
            sched.examination = examination
            sched.save()
            messages.success(request, f"Scheduled exam for {sched.subject.code} on {sched.exam_date}.")
            return redirect('academics:admin_exam_schedule', examination_id=examination.id)
    else:
        form = ExamScheduleForm(program=examination.program, semester=examination.semester)

    return render(request, 'academics/admin_exam_schedule.html', {
        'examination': examination,
        'schedules': schedules,
        'form': form,
    })


@role_required('admin')
def admin_result_approval_view(request):
    status_filter = request.GET.get('status', 'Under Review').strip()
    exam_id = request.GET.get('examination', '').strip()
    subject_id = request.GET.get('subject', '').strip()

    marks_qs = Marks.objects.select_related('student', 'student__user', 'examination', 'subject', 'entered_by').order_by('-updated_at')

    if status_filter:
        marks_qs = marks_qs.filter(status=status_filter)
    if exam_id:
        marks_qs = marks_qs.filter(examination_id=exam_id)
    if subject_id:
        marks_qs = marks_qs.filter(subject_id=subject_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        selected_ids = request.POST.getlist('selected_marks')

        if not selected_ids:
            messages.warning(request, "No marks records selected.")
        else:
            records = Marks.objects.filter(id__in=selected_ids)
            if action == 'approve':
                records.update(status='Approved')
                messages.success(request, f"Approved {records.count()} marks records.")
            elif action == 'publish':
                records.update(status='Published')
                exam_ids = records.values_list('examination_id', flat=True).distinct()
                for eid in exam_ids:
                    Examination.objects.filter(id=eid).update(status='Results Published', result_publish_date=datetime.date.today())
                messages.success(request, f"Published results for {records.count()} records.")
            elif action == 'reject':
                records.update(status='Draft')
                messages.info(request, f"Returned {records.count()} records to Draft for correction.")
            elif action == 'unpublish':
                records.update(status='Approved')
                messages.warning(request, f"Unpublished {records.count()} records back to Approved state.")

        return redirect('academics:admin_result_approval')

    examinations = Examination.objects.all().order_by('-start_date')
    subjects = Subject.objects.filter(is_active=True)

    paginator = Paginator(marks_qs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'academics/admin_result_approval.html', {
        'page_obj': page_obj,
        'examinations': examinations,
        'subjects': subjects,
        'status_filter': status_filter,
        'selected_exam': exam_id,
        'selected_subject': subject_id,
        'pending_approvals_count': Marks.objects.filter(status='Under Review').count(),
        'published_count': Marks.objects.filter(status='Published').count(),
    })


@role_required_multi(['admin', 'faculty'])
def academic_analytics_view(request):
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)

    published_marks = Marks.objects.filter(status='Published').select_related('subject', 'examination', 'student')

    if user_role == 'faculty':
        faculty_profile = getattr(request.user, 'faculty_profile', None)
        if faculty_profile:
            published_marks = published_marks.filter(subject__in=faculty_profile.subjects.all())

    dept_id = request.GET.get('department')
    prog_id = request.GET.get('program')
    exam_id = request.GET.get('examination')

    if dept_id:
        published_marks = published_marks.filter(subject__program__department_id=dept_id)
    if prog_id:
        published_marks = published_marks.filter(subject__program_id=prog_id)
    if exam_id:
        published_marks = published_marks.filter(examination_id=exam_id)

    total_records = published_marks.count()
    stats = published_marks.aggregate(
        avg_marks=Avg('total_marks'),
        max_marks=Max('total_marks'),
        min_marks=Min('total_marks')
    )

    passed_count = published_marks.exclude(grade='F').count()
    failed_count = published_marks.filter(grade='F').count()
    pass_percentage = round((passed_count / total_records * 100), 1) if total_records > 0 else 0.0

    grades = ['A+', 'A', 'B+', 'B', 'C', 'D', 'F']
    grade_counts = {g: published_marks.filter(grade=g).count() for g in grades}

    subject_stats = []
    subjects_in_marks = Subject.objects.filter(marks_records__in=published_marks).distinct()
    for sub in subjects_in_marks:
        sub_marks = published_marks.filter(subject=sub)
        sub_total = sub_marks.count()
        sub_avg = sub_marks.aggregate(a=Avg('total_marks'))['a'] or 0
        sub_pass = sub_marks.exclude(grade='F').count()
        sub_pass_pct = round((sub_pass / sub_total * 100), 1) if sub_total > 0 else 0.0
        subject_stats.append({
            'subject': sub,
            'total_students': sub_total,
            'average_marks': round(sub_avg, 2),
            'pass_percentage': sub_pass_pct,
        })

    departments = Department.objects.filter(is_active=True)
    programs = Program.objects.filter(is_active=True)
    examinations = Examination.objects.all().order_by('-start_date')

    return render(request, 'academics/performance_analytics.html', {
        'total_records': total_records,
        'avg_marks': round(stats['avg_marks'] or 0, 2),
        'max_marks': stats['max_marks'] or 0,
        'min_marks': stats['min_marks'] or 0,
        'pass_percentage': pass_percentage,
        'passed_count': passed_count,
        'failed_count': failed_count,
        'grade_counts': grade_counts,
        'grade_labels': grades,
        'grade_values': [grade_counts[g] for g in grades],
        'subject_stats': subject_stats,
        'departments': departments,
        'programs': programs,
        'examinations': examinations,
        'selected_department': dept_id,
        'selected_program': prog_id,
        'selected_exam': exam_id,
    })

