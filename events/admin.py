from django.contrib import admin
from .models import Event, EventRegistration

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    # Existing EventAdmin is already defined in events/admin.py – we keep it unchanged.
    pass

@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = ('event', 'student', 'status', 'registration_date', 'updated_at')
    list_filter = ('status', 'event__category', 'event__status')
    search_fields = ('event__title', 'student__user__username', 'student__student_id')
    ordering = ('-registration_date',)
    raw_id_fields = ('event', 'student')
    readonly_fields = ('registration_date', 'created_at', 'updated_at')
    fieldsets = (
        ('Registration Info', {'fields': ('event', 'student', 'status')}),
        ('Timestamps', {'fields': ('registration_date', 'created_at', 'updated_at')}),
    )
