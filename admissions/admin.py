from django.contrib import admin
from .models import Admission, AdmissionStatusHistory


class AdmissionStatusHistoryInline(admin.TabularInline):
    model = AdmissionStatusHistory
    extra = 0
    readonly_fields = ('previous_status', 'new_status', 'changed_by', 'remarks', 'created_at')
    can_delete = False


@admin.register(Admission)
class AdmissionAdmin(admin.ModelAdmin):
    list_display = (
        'application_number', 'applicant_name', 'email', 'phone',
        'department', 'program', 'academic_year', 'status', 'created_at'
    )
    list_filter = ('status', 'academic_year', 'department', 'gender')
    search_fields = ('application_number', 'applicant_name', 'email', 'phone')
    readonly_fields = ('application_number', 'created_at', 'updated_at', 'reviewed_at')
    ordering = ('-created_at',)
    inlines = [AdmissionStatusHistoryInline]
    fieldsets = (
        ('Application Info', {
            'fields': ('application_number', 'user', 'status', 'academic_year', 'department', 'program', 'admin_remarks')
        }),
        ('Personal Details', {
            'fields': ('applicant_name', 'email', 'phone', 'date_of_birth', 'gender', 'address')
        }),
        ('Academic Qualifications', {
            'fields': ('previous_qualification', 'previous_institution', 'percentage_or_cgpa', 'passing_year')
        }),
        ('Documents', {
            'fields': ('photograph', 'marksheet', 'identity_document', 'additional_document')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'reviewed_at', 'reviewed_by'),
            'classes': ('collapse',)
        }),
    )


@admin.register(AdmissionStatusHistory)
class AdmissionStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('admission', 'previous_status', 'new_status', 'changed_by', 'created_at')
    list_filter = ('new_status',)
    readonly_fields = ('created_at',)
    search_fields = ('admission__application_number', 'admission__applicant_name')
    ordering = ('-created_at',)
