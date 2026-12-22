from django.contrib import admin
from .models import ContactMessage, Notice, AcademicCalendarEvent, Document


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

    actions = ['mark_as_read', 'mark_as_unread']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = "Mark selected messages as read"

    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
    mark_as_unread.short_description = "Mark selected messages as unread"


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'priority', 'department', 'is_published', 'publication_date', 'expiry_date', 'created_by')
    list_filter = ('category', 'priority', 'is_published', 'department')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    date_hierarchy = 'publication_date'


@admin.register(AcademicCalendarEvent)
class AcademicCalendarEventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_type', 'start_date', 'end_date', 'department', 'is_published', 'created_by')
    list_filter = ('event_type', 'is_published', 'department')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('start_date',)
    date_hierarchy = 'start_date'


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'department', 'is_published', 'is_restricted', 'downloads_count', 'uploaded_by', 'upload_date')
    list_filter = ('category', 'is_published', 'is_restricted', 'department')
    search_fields = ('title', 'description')
    readonly_fields = ('downloads_count', 'upload_date', 'updated_at')
    ordering = ('-upload_date',)

# Register ContentBlock for missing topics
from .models import ContentBlock
@admin.register(ContentBlock)
class ContentBlockAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'is_published', 'created_at')
    list_filter = ('topic', 'is_published')
    search_fields = ('title', 'body')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
