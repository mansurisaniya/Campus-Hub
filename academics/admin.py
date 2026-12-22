from django.contrib import admin
from .models import (
    Program, Subject, StudentSubjectEnrollment, Attendance,
    Assignment, AssignmentSubmission, StudyMaterial, Timetable,
    Examination, ExamSchedule, Marks, Scholarship
)

# ... existing admin registrations remain unchanged ...

@admin.register(Scholarship)
class ScholarshipAdmin(admin.ModelAdmin):
    list_display = ('name', 'amount', 'opening_date', 'closing_date', 'is_active')
    list_filter = ('is_active', 'opening_date', 'closing_date')
    search_fields = ('name', 'description')
    ordering = ('-opening_date',)



class SubjectInline(admin.TabularInline):
    model = Subject
    extra = 1
    fields = ('code', 'name', 'semester', 'credits', 'is_active')


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'department', 'degree_type', 'duration', 'fees', 'intake', 'is_active')
    list_filter = ('department', 'degree_type', 'is_active')
    search_fields = ('name', 'code', 'department__name')
    inlines = [SubjectInline]
    ordering = ('name',)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'program', 'semester', 'credits', 'is_active')
    list_filter = ('program__department', 'program', 'semester', 'is_active')
    search_fields = ('name', 'code', 'program__name')
    ordering = ('program', 'semester', 'code')


@admin.register(StudentSubjectEnrollment)
class StudentSubjectEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'academic_year', 'semester', 'status', 'enrollment_date')
    list_filter = ('academic_year', 'semester', 'status', 'subject__program')
    search_fields = ('student__student_id', 'student__user__first_name', 'student__user__last_name', 'subject__code')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'faculty', 'date', 'status')
    list_filter = ('status', 'date', 'subject', 'faculty')
    search_fields = ('student__student_id', 'student__user__first_name', 'student__user__last_name', 'subject__code')


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'faculty', 'deadline', 'max_marks', 'status')
    list_filter = ('status', 'subject', 'faculty', 'deadline')
    search_fields = ('title', 'subject__code', 'faculty__user__first_name', 'faculty__user__last_name')


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'student', 'submitted_at', 'marks', 'status')
    list_filter = ('status', 'assignment__subject')
    search_fields = ('student__student_id', 'student__user__first_name', 'assignment__title')


@admin.register(StudyMaterial)
class StudyMaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'faculty', 'material_type', 'upload_date', 'is_active')
    list_filter = ('material_type', 'is_active', 'subject', 'faculty')
    search_fields = ('title', 'subject__code')


@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ('program', 'semester', 'day', 'start_time', 'end_time', 'subject', 'faculty', 'room')
    list_filter = ('day', 'program', 'semester', 'faculty')
    search_fields = ('subject__code', 'room', 'faculty__user__first_name')


class ExamScheduleInline(admin.TabularInline):
    model = ExamSchedule
    extra = 1


@admin.register(Examination)
class ExaminationAdmin(admin.ModelAdmin):
    list_display = ('name', 'examination_type', 'program', 'semester', 'start_date', 'end_date', 'status', 'result_publish_date')
    list_filter = ('examination_type', 'status', 'program', 'semester', 'academic_year')
    search_fields = ('name', 'program__name', 'academic_year')
    inlines = [ExamScheduleInline]


@admin.register(ExamSchedule)
class ExamScheduleAdmin(admin.ModelAdmin):
    list_display = ('examination', 'subject', 'exam_date', 'start_time', 'end_time', 'room', 'exam_type')
    list_filter = ('exam_date', 'exam_type', 'examination__program', 'examination__semester')
    search_fields = ('examination__name', 'subject__code', 'subject__name', 'room')


@admin.register(Marks)
class MarksAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'examination', 'total_marks', 'maximum_marks', 'grade', 'grade_point', 'status')
    list_filter = ('status', 'grade', 'examination', 'subject__program', 'subject__semester')
    search_fields = ('student__student_id', 'student__user__first_name', 'student__user__last_name', 'subject__code', 'subject__name')
    raw_id_fields = ('student', 'entered_by')

