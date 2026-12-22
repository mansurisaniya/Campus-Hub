from django.urls import path
from . import views

app_name = 'events'

urlpatterns = [
    path('', views.event_list_view, name='event_list'),
    path('<int:pk>/', views.event_detail_view, name='event_detail'),
]
