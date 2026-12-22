from django.contrib import admin
from .models import Department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'head_of_department', 'email', 'established_year', 'is_active')
    list_filter = ('is_active', 'established_year')
    search_fields = ('name', 'code', 'head_of_department', 'email')
    ordering = ('name',)
