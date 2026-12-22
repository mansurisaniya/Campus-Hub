from django.urls import path
from . import views

app_name = 'departments'

urlpatterns = [
    path('', views.department_list_view, name='department_list'),
    path('<int:pk>/', views.department_detail_view, name='department_detail'),
]
