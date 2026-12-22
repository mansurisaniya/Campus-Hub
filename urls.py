from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from academics import views as academic_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('accounts/', include('accounts.urls')),
    path('departments/', include('departments.urls')),
    path('academics/', include('academics.urls')),
    path('admissions/', include('admissions.urls')),
    path('grievances/', include('grievances.urls')),
    path('events/', include('events.urls')),
    path('assistant/', include('campus_assistant.urls')),


    path('student/examinations/', academic_views.student_examinations_view, name='root_student_examinations'),
    path('student/results/', academic_views.student_results_view, name='root_student_results'),
]


handler404 = 'core.views.error_404_view'
handler403 = 'core.views.error_403_view'
handler500 = 'core.views.error_500_view'

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
