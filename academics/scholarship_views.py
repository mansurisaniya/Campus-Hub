from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from accounts.views import role_required
from .models import Scholarship, ScholarshipApplication

# Existing student view (preserved)
@role_required('student')
def scholarship_list_view(request):
    scholarships = Scholarship.objects.filter(is_active=True).order_by('-opening_date')
    return render(request, 'scholarships/list.html', {'scholarships': scholarships})

# Admin-only application management view
@role_required('admin')
def admin_scholarship_application_list(request):
    """Admin view to list and manage scholarship applications.
    Supports filtering by status and searching by student name or scholarship name.
    Allows updating the status of an application via POST.
    """
    if request.method == "POST":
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
