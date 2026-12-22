from django.urls import path
from . import views

app_name = 'grievances'

urlpatterns = [
    # Student Workflow URLs (also mapped directly to /student/complaints/ in root URLs)
    path('', views.student_complaints_dashboard_view, name='student_dashboard'),
    path('new/', views.student_complaint_create_view, name='student_create'),
    path('<str:complaint_number>/', views.student_complaint_detail_view, name='student_detail'),
    path('<str:complaint_number>/attachment/', views.complaint_attachment_download_view, name='attachment_download'),

    # Admin Grievance Committee URLs
    path('admin/dashboard/', views.admin_grievance_dashboard_view, name='admin_dashboard'),
    path('admin/<str:complaint_number>/', views.admin_complaint_detail_view, name='admin_detail'),

    # Faculty / Operational Staff Assigned View
    path('assigned/tasks/', views.faculty_assigned_complaints_view, name='faculty_assigned'),

    # Helper JSON API
    path('api/issue-types/<int:category_id>/', views.api_issue_types_by_category, name='api_issue_types'),
]
