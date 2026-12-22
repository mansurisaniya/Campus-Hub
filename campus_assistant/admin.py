from django.contrib import admin

from .models import CampusFAQ, UnansweredQuery


@admin.register(CampusFAQ)
class CampusFAQAdmin(admin.ModelAdmin):
    list_display = ('title', 'keywords', 'priority', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('title', 'keywords', 'answer')
    ordering = ('-priority', 'title')


@admin.register(UnansweredQuery)
class UnansweredQueryAdmin(admin.ModelAdmin):
    list_display = ('question', 'hit_count', 'is_resolved', 'last_asked_at')
    list_filter = ('is_resolved',)
    search_fields = ('question',)
    readonly_fields = ('question', 'hit_count', 'first_asked_at', 'last_asked_at')
