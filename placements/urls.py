from django.urls import path
from . import views

app_name = 'placements'

urlpatterns = [
    # Opportunity detail
    path('opportunity/<int:pk>/', views.OpportunityDetailView.as_view(), name='opportunity_detail'),
]
