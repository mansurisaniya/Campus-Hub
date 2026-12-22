from django.contrib import admin
from .models import (
    ComplaintCategory, IssueType, Complaint,
    ComplaintStatusHistory, ComplaintFollowUp
)


class IssueTypeInline(admin.TabularInline):
    model = IssueType
    extra = 1
    fields = ('name', 'suggested_priority', 'is_safety_related', 'is_active')


@admin.register(ComplaintCategory)
class ComplaintCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    inlines = [IssueTypeInline]


@admin.register(IssueType)
class IssueTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'suggested_priority', 'is_safety_related', 'is_active')
    list_filter = ('category', 'suggested_priority', 'is_safety_related', 'is_active')
    search_fields = ('name', 'category__name')


class ComplaintStatusHistoryInline(admin.TabularInline):
    model = ComplaintStatusHistory
    extra = 0
    readonly_fields = ('previous_status', 'new_status', 'changed_by', 'remarks', 'is_internal_only', 'created_at')
    can_delete = False


class ComplaintFollowUpInline(admin.TabularInline):
    model = ComplaintFollowUp
    extra = 0
    readonly_fields = ('sender', 'message', 'attachment', 'is_from_student', 'created_at')
    can_delete = False


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        'complaint_number', 'student', 'category', 'issue_type',
        'subject', 'status', 'priority', 'is_safety_flagged',
        'assigned_to', 'created_at'
    )
    list_filter = ('status', 'priority', 'category', 'is_safety_flagged', 'department')
    search_fields = (
        'complaint_number', 'subject', 'description',
        'student__student_id', 'student__user__first_name', 'student__user__last_name'
    )
    readonly_fields = ('complaint_number', 'created_at', 'updated_at', 'resolved_at')
    ordering = ('-created_at',)
    inlines = [ComplaintStatusHistoryInline, ComplaintFollowUpInline]
    fieldsets = (
        ('Complaint Overview', {
            'fields': ('complaint_number', 'student', 'status', 'priority', 'is_safety_flagged')
        }),
        ('Complaint Details', {
            'fields': ('category', 'issue_type', 'department', 'location', 'subject', 'description', 'incident_date', 'attachment')
        }),
        ('Assignment & Resolution', {
            'fields': ('assigned_to', 'assigned_department', 'is_anonymous_to_assigned_staff', 'admin_notes', 'resolution_description')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'resolved_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ComplaintStatusHistory)
class ComplaintStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'previous_status', 'new_status', 'changed_by', 'is_internal_only', 'created_at')
    list_filter = ('new_status', 'is_internal_only')
    readonly_fields = ('created_at',)
    search_fields = ('complaint__complaint_number',)
    ordering = ('-created_at',)
