from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import DetailView
from django.contrib import messages
from django.urls import reverse_lazy
from django.utils import timezone
from django.http import FileResponse, Http404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from .models import Opportunity

class OpportunityDetailView(DetailView):
    model = Opportunity
    template_name = 'placements/opportunity_detail.html'
    context_object_name = 'opportunity'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # No apply button in Phase 7.3 removal
        context['can_apply'] = False
        return context
