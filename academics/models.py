from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from departments.models import Department
from .validators import validate_academic_file


def calculate_grade_and_point(percentage):
    if percentage >= 90:
        return 'A+', Decimal('10.00')
    elif percentage >= 80:
        return 'A', Decimal('9.00')
    elif percentage >= 70:
        return 'B+', Decimal('8.00')
    elif percentage >= 60:
        return 'B', Decimal('7.00')
    elif percentage >= 50:
        return 'C', Decimal('6.00')
    elif percentage >= 40:
        return 'D', Decimal('5.00')
    else:
        return 'F', Decimal('0.00')



class Program(models.Model):
    DEGREE_CHOICES = (
        ('UG', 'Undergraduate'),
        ('PG', 'Postgraduate'),
        ('Diploma', 'Diploma'),
        ('Doctorate', 'Doctorate/PhD'),
    )

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='programs')
    degree_type = models.CharField(max_length=20, choices=DEGREE_CHOICES, default='UG')
    duration = models.CharField(max_length=50, default='3 Years')
    description = models.TextField()
    eligibility = models.TextField()
    fees = models.DecimalField(max_digits=10, decimal_places=2, default=50000.00)
    intake = models.PositiveIntegerField(default=60)
    career_opportunities = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Program'
        verbose_name_plural = 'Programs'

    def __str__(self):
        return f"{self.name} ({self.code})"


class Subject(models.Model):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, unique=True)
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='subjects')
    semester = models.PositiveIntegerField(default=1)
    credits = models.PositiveIntegerField(default=3)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['program', 'semester', 'code']
        verbose_name = 'Subject'
        verbose_name_plural = 'Subjects'

    def __str__(self):
        return f"{self.code} - {self.name} (Sem {self.semester})"


class StudentSubjectEnrollment(models.Model):
    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Completed', 'Completed'),
        ('Dropped', 'Dropped'),
    )

    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='subject_enrollments')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='enrolled_students')
    academic_year = models.CharField(max_length=20, default='2024-2025')
    semester = models.PositiveIntegerField(default=1)
    enrollment_date = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')

    class Meta:
        ordering = ['academic_year', 'semester', 'subject']
        unique_together = ['student', 'subject', 'academic_year', 'semester']
        verbose_name = 'Student Subject Enrollment'
        verbose_name_plural = 'Student Subject Enrollments'

    def __str__(self):
        return f"{self.student.user.get_full_name() or self.student.student_id} -> {self.subject.code} ({self.status})"


class Attendance(models.Model):
    STATUS_CHOICES = (
        ('Present', 'Present'),
        ('Absent', 'Absent'),
        ('Late', 'Late'),
    )

    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='attendance_records')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='attendance_records')
    faculty = models.ForeignKey('accounts.FacultyProfile', on_delete=models.CASCADE, related_name='marked_attendances')
    date = models.DateField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='Present')
    remarks = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', 'subject', 'student']
        unique_together = ['student', 'subject', 'date']
        verbose_name = 'Attendance Record'
        verbose_name_plural = 'Attendance Records'

    def __str__(self):
        return f"{self.student.student_id} - {self.subject.code} on {self.date}: {self.status}"


class Assignment(models.Model):
    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Closed', 'Closed'),
    )

    title = models.CharField(max_length=200)
    description = models.TextField()
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='assignments')
    faculty = models.ForeignKey('accounts.FacultyProfile', on_delete=models.CASCADE, related_name='created_assignments')
    assigned_date = models.DateField(auto_now_add=True)
    deadline = models.DateTimeField()
    attachment = models.FileField(upload_to='assignments/', validators=[validate_academic_file], blank=True, null=True)
    max_marks = models.PositiveIntegerField(default=100)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='Active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-deadline']
        verbose_name = 'Assignment'
        verbose_name_plural = 'Assignments'

    def __str__(self):
        return f"{self.title} ({self.subject.code})"


class AssignmentSubmission(models.Model):
    STATUS_CHOICES = (
        ('Submitted', 'Submitted'),
        ('Late', 'Late Submission'),
        ('Evaluated', 'Evaluated'),
    )

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='assignment_submissions')
    submission_file = models.FileField(upload_to='submissions/', validators=[validate_academic_file])
    submitted_at = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True, null=True)
    marks = models.PositiveIntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Submitted')

    class Meta:
        ordering = ['-submitted_at']
        unique_together = ['assignment', 'student']
        verbose_name = 'Assignment Submission'
        verbose_name_plural = 'Assignment Submissions'

    def __str__(self):
        return f"{self.student.student_id} -> {self.assignment.title} ({self.status})"


class StudyMaterial(models.Model):
    TYPE_CHOICES = (
        ('Lecture Notes', 'Lecture Notes'),
        ('PDF', 'PDF Document'),
        ('Presentation', 'Presentation (PPT)'),
        ('Reference Material', 'Reference Material'),
        ('Syllabus', 'Syllabus'),
        ('Other', 'Other'),
    )

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='study_materials')
    faculty = models.ForeignKey('accounts.FacultyProfile', on_delete=models.CASCADE, related_name='uploaded_materials')
    material_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='Lecture Notes')
    file = models.FileField(upload_to='study_materials/', validators=[validate_academic_file])
    upload_date = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-upload_date']
        verbose_name = 'Study Material'
        verbose_name_plural = 'Study Materials'

    def __str__(self):
        return f"{self.title} - {self.subject.code} ({self.material_type})"


class Timetable(models.Model):
    DAY_CHOICES = (
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
    )

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='timetable_entries')
    semester = models.PositiveIntegerField(default=1)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='timetable_slots')
    faculty = models.ForeignKey('accounts.FacultyProfile', on_delete=models.CASCADE, related_name='timetable_slots')
    day = models.CharField(max_length=15, choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=50, default='Room 101')
    academic_year = models.CharField(max_length=20, default='2024-2025')

    class Meta:
        ordering = ['day', 'start_time']
        verbose_name = 'Timetable Entry'
        verbose_name_plural = 'Timetable Entries'

    def __str__(self):
        return f"{self.program.code} (Sem {self.semester}) - {self.day} {self.start_time.strftime('%H:%M')}: {self.subject.code}"


class Examination(models.Model):
    EXAM_TYPE_CHOICES = (
        ('Internal', 'Internal'),
        ('Mid Semester', 'Mid Semester'),
        ('End Semester', 'End Semester'),
        ('Practical', 'Practical'),
        ('Supplementary', 'Supplementary'),
    )
    STATUS_CHOICES = (
        ('Upcoming', 'Upcoming'),
        ('Ongoing', 'Ongoing'),
        ('Completed', 'Completed'),
        ('Results Published', 'Results Published'),
    )

    name = models.CharField(max_length=150)
    examination_type = models.CharField(max_length=30, choices=EXAM_TYPE_CHOICES, default='End Semester')
    academic_year = models.CharField(max_length=20, default='2024-2025')
    semester = models.PositiveIntegerField(default=1)
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='examinations')
    start_date = models.DateField()
    end_date = models.DateField()
    result_publish_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='Upcoming')
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date', 'program', 'semester']
        verbose_name = 'Examination'
        verbose_name_plural = 'Examinations'

    def __str__(self):
        return f"{self.name} - {self.program.code} (Sem {self.semester})"


class ExamSchedule(models.Model):
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name='schedules')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='exam_schedules')
    exam_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=50, default='Hall A')
    exam_type = models.CharField(max_length=30, default='Theory')
    instructions = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['exam_date', 'start_time']
        unique_together = ['examination', 'subject']
        verbose_name = 'Exam Schedule'
        verbose_name_plural = 'Exam Schedules'

    def __str__(self):
        return f"{self.examination.name} - {self.subject.code} on {self.exam_date}"


class Marks(models.Model):
    STATUS_CHOICES = (
        ('Draft', 'Draft'),
        ('Under Review', 'Under Review'),
        ('Approved', 'Approved'),
        ('Published', 'Published'),
    )

    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='marks_records')
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name='marks_records')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='marks_records')
    internal_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    external_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    practical_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    total_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    maximum_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('100.00'))
    grade = models.CharField(max_length=5, blank=True)
    grade_point = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    remarks = models.CharField(max_length=200, blank=True, null=True)
    entered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='entered_marks')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['examination', 'subject', 'student']
        unique_together = ['student', 'examination', 'subject']
        verbose_name = 'Marks Record'
        verbose_name_plural = 'Marks Records'

    def save(self, *args, **kwargs):
        self.total_marks = Decimal(str(self.internal_marks or 0)) + Decimal(str(self.external_marks or 0)) + Decimal(str(self.practical_marks or 0))
        max_m = Decimal(str(self.maximum_marks or 100))
        percentage = (self.total_marks / max_m * 100) if max_m > 0 else Decimal('0.00')
        grade, point = calculate_grade_and_point(percentage)
        self.grade = grade
        self.grade_point = point
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.student_id} - {self.subject.code} ({self.examination.name}): {self.grade} ({self.total_marks}/{self.maximum_marks})"


from django.core.exceptions import ValidationError

class Scholarship(models.Model):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True, null=True)
    eligibility_criteria = models.TextField(blank=True, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    opening_date = models.DateField()
    closing_date = models.DateField()
    required_documents = models.TextField(help_text='Comma‑separated list or description', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-opening_date']
        verbose_name = 'Scholarship'
        verbose_name_plural = 'Scholarships'

    def clean(self):
        if self.closing_date and self.opening_date and self.closing_date < self.opening_date:
            raise ValidationError({'closing_date': 'Closing date cannot be earlier than opening date.'})

    def __str__(self):
        return f"{self.name} ({'Active' if self.is_active else 'Inactive'})"


class ScholarshipApplication(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    )
    scholarship = models.ForeignKey('Scholarship', on_delete=models.CASCADE, related_name='applications')
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='scholarship_applications')
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    class Meta:
        unique_together = ('scholarship', 'student')
        ordering = ['-applied_at']
        verbose_name = 'Scholarship Application'
        verbose_name_plural = 'Scholarship Applications'

    def __str__(self):
        return f"{self.student.user.get_full_name() or self.student.student_id} - {self.scholarship.name} ({self.status})"
