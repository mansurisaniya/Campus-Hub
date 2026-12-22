from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Core Public Pages
    path('', views.home_view, name='home'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),

    # Phase 5: Notices & Circulars
    path('notices/', views.notice_list_view, name='notice_list'),
    path('notices/manage/', views.notice_manage_view, name='notice_manage'),
    path('notices/create/', views.notice_create_view, name='notice_create'),
    path('notices/<int:pk>/', views.notice_detail_view, name='notice_detail'),
    path('notices/<int:pk>/edit/', views.notice_edit_view, name='notice_edit'),

    # Phase 5: Academic Calendar
    path('academic-calendar/', views.academic_calendar_view, name='academic_calendar'),
    path('academic-calendar/create/', views.academic_calendar_create_view, name='academic_calendar_create'),
    path('academic-calendar/<int:pk>/edit/', views.academic_calendar_edit_view, name='academic_calendar_edit'),

    # Phase 5: Digital Document Center
    path('documents/', views.document_list_view, name='document_list'),
    path('documents/upload/', views.document_upload_view, name='document_upload'),
    path('documents/<int:pk>/download/', views.document_download_view, name='document_download'),
]
