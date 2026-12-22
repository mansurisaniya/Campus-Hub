from django.contrib import admin
from .models import Company, Opportunity

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'website')
    search_fields = ('name', 'website')

@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'opportunity_type', 'work_location', 'work_mode', 'status', 'deadline')
    list_filter = ('opportunity_type', 'work_mode', 'status')
    search_fields = ('title', 'company__name', 'work_location')
    ordering = ('deadline',)
    raw_id_fields = ('company', 'department')

    # Application admin removed as part of Phase 7.3 removal
