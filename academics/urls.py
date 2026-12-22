from django.urls import path
from . import views

app_name = 'academics'

urlpatterns = [
    # Program & Subject catalog
    path('programs/', views.program_list_view, name='program_list'),
    path('programs/<int:pk>/', views.program_detail_view, name='program_detail'),
    path('subjects/', views.subject_list_view, name='subject_list'),

    # Attendance
    path('attendance/mark/', views.mark_attendance_view, name='mark_attendance'),
    path('attendance/student/', views.student_attendance_view, name='student_attendance'),

    # Assignments
    path('assignments/faculty/', views.faculty_assignment_list_view, name='faculty_assignment_list'),
    path('assignments/create/', views.create_assignment_view, name='create_assignment'),
    path('assignments/student/', views.student_assignment_list_view, name='student_assignment_list'),
    path('assignments/<int:pk>/submit/', views.submit_assignment_view, name='submit_assignment'),
    path('assignments/<int:pk>/evaluate/', views.faculty_evaluate_submission_view, name='evaluate_submission'),

    # Study Materials
    path('materials/student/', views.student_material_list_view, name='student_material_list'),
    path('materials/faculty/', views.faculty_material_list_view, name='faculty_material_list'),
    path('materials/upload/', views.upload_material_view, name='upload_material'),

    # Timetable
    path('timetable/student/', views.student_timetable_view, name='student_timetable'),
    path('timetable/faculty/', views.faculty_timetable_view, name='faculty_timetable'),

    # Phase 4: Examinations & Results
    path('student/examinations/', views.student_examinations_view, name='student_examinations'),
    path('student/results/', views.student_results_view, name='student_results'),
    path('student/results/print/<int:examination_id>/', views.printable_result_view, name='printable_result'),

    path('faculty/marks/', views.faculty_marks_list_view, name='faculty_marks_list'),
    path('faculty/marks/entry/<int:examination_id>/<int:subject_id>/', views.faculty_marks_entry_view, name='faculty_marks_entry'),

    path('admin/examinations/', views.admin_examinations_view, name='admin_examinations'),
    path('admin/examinations/create/', views.admin_examination_create_view, name='admin_examination_create'),
    path('admin/examinations/<int:pk>/edit/', views.admin_examination_create_view, name='admin_examination_edit'),
    path('admin/examinations/<int:examination_id>/schedule/', views.admin_exam_schedule_view, name='admin_exam_schedule'),
    path('admin/results/approval/', views.admin_result_approval_view, name='admin_result_approval'),

    path('analytics/', views.academic_analytics_view, name='academic_analytics'),
    path('scholarships/', views.scholarship_list_view, name='scholarship_list'),
    path('scholarships/<int:pk>/', views.scholarship_detail_view, name='scholarship_detail'),
    path('scholarships/my-applications/', views.my_scholarship_applications_view, name='my_scholarship_applications'),
    path('admin/scholarships/applications/', views.admin_scholarship_application_list, name='admin_scholarship_applications'),
]

