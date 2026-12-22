from django.urls import path
from . import views

app_name = 'admissions'

urlpatterns = [
    # Public Admissions Page
    path('', views.admissions_overview_view, name='overview'),
    path('apply/', views.admission_apply_view, name='apply'),
    path('confirmation/<str:application_number>/', views.admission_confirmation_view, name='confirmation'),
    path('track/', views.admission_track_view, name='track'),
    path('documents/<int:admission_id>/<str:doc_type>/', views.admission_document_download_view, name='document_download'),

    # Admin Management
    path('admin/', views.admin_admissions_dashboard_view, name='admin_dashboard'),
    path('admin/<int:pk>/', views.admin_admission_detail_view, name='admin_detail'),
    path('admin/<int:pk>/enroll/', views.admin_admission_enroll_view, name='admin_enroll'),

    # API
    path('api/programs-by-department/<int:department_id>/', views.api_programs_by_department, name='api_programs_by_dept'),
]
