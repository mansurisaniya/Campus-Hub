from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/student/', views.student_dashboard_view, name='student_dashboard'),
    path('dashboard/faculty/', views.faculty_dashboard_view, name='faculty_dashboard'),
    path('dashboard/admin/', views.admin_dashboard_view, name='admin_dashboard'),
    path('faculty/', views.faculty_directory_view, name='faculty_directory'),
    path('faculty/<int:pk>/', views.faculty_detail_view, name='faculty_detail'),
    path('students/', views.student_directory_view, name='student_directory'),
    path('profile/', views.academic_profile_view, name='academic_profile'),
]
