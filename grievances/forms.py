import re
from datetime import date
from django import forms
from django.utils import timezone
from departments.models import Department
from .models import ComplaintCategory, IssueType, Complaint, ComplaintFollowUp


def is_repetitive_text(text):
    clean = text.strip().lower()
    # Check for single character repeated 10+ times
    if re.search(r'(.)\1{9,}', clean):
        return True
    # Check for repetitive short word patterns (e.g. "test test test test test test")
    words = clean.split()
    if len(words) >= 5 and len(set(words)) <= 2:
        return True
    return False


class ComplaintSubmissionForm(forms.ModelForm):
    confirm_duplicate = forms.BooleanField(
        required=False,
        widget=forms.HiddenInput(),
        help_text="Flag to indicate student acknowledges warning about similar open complaint."
    )

    class Meta:
        model = Complaint
        fields = [
            'category', 'issue_type', 'department', 'location',
            'subject', 'description', 'incident_date', 'attachment',
            'is_anonymous_to_assigned_staff', 'confirm_duplicate'
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select', 'id': 'id_complaint_category'}),
            'issue_type': forms.Select(attrs={'class': 'form-select', 'id': 'id_complaint_issue_type'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Science Block, 2nd Floor, Room 204 or Lab 3'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Brief summary of the issue'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 5, 
                'placeholder': 'Provide clear, constructive details about what occurred, when, and any impact (minimum 20 characters, maximum 1000 characters)...'
            }),
            'incident_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
            'is_anonymous_to_assigned_staff': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Populate category and other lookups as before
        self.fields['category'].queryset = ComplaintCategory.objects.filter(is_active=True)
        # Dynamically set issue_type queryset based on selected category (if any)
        if self.data.get('category'):
            try:
                cat_id = int(self.data.get('category'))
                self.fields['issue_type'].queryset = IssueType.objects.filter(category_id=cat_id, is_active=True)
            except (ValueError, TypeError):
                self.fields['issue_type'].queryset = IssueType.objects.none()
        else:
            self.fields['issue_type'].queryset = IssueType.objects.none()
        # Show only the issue name (no "Category →" prefix) in the dropdown
        self.fields['issue_type'].label_from_instance = lambda obj: obj.name
        self.fields['department'].queryset = Department.objects.filter(is_active=True)
        self.fields['incident_date'].initial = date.today()

    def clean_subject(self):
        subject = self.cleaned_data.get('subject', '').strip()
        if len(subject) < 5:
            raise forms.ValidationError("Subject must be at least 5 characters long.")
        if is_repetitive_text(subject):
            raise forms.ValidationError("Subject contains invalid or repetitive text pattern.")
        return subject

    def clean_description(self):
        desc = self.cleaned_data.get('description', '').strip()
        if len(desc) < 20:
            raise forms.ValidationError("Description must contain at least 20 meaningful characters explaining the issue.")
        if len(desc) > 1000:
            raise forms.ValidationError("Description cannot exceed 1,000 characters.")
        if is_repetitive_text(desc):
            raise forms.ValidationError("Description contains obviously repetitive or invalid text pattern.")
        return desc

    def clean_incident_date(self):
        inc_date = self.cleaned_data.get('incident_date')
        if inc_date and inc_date > date.today():
            raise forms.ValidationError("Incident date cannot be in the future.")
        return inc_date

    def clean(self):
        cleaned_data = super().clean()
        cat = cleaned_data.get('category')
        issue = cleaned_data.get('issue_type')
        if cat and issue:
            if issue.category != cat:
                self.add_error('issue_type', f"Selected issue type '{issue.name}' does not belong to category '{cat.name}'.")
        return cleaned_data


class ComplaintFollowUpForm(forms.ModelForm):
    class Meta:
        model = ComplaintFollowUp
        fields = ['message', 'attachment']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4, 
                'placeholder': 'Provide additional details, answers to admin inquiries, or status updates...'
            }),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean_message(self):
        msg = self.cleaned_data.get('message', '').strip()
        if len(msg) < 5:
            raise forms.ValidationError("Please provide a response of at least 5 characters.")
        return msg


class AdminComplaintReviewForm(forms.ModelForm):
    status_notes = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 3, 
            'placeholder': 'Public note/update visible to student regarding this status transition...'
        }),
        required=False,
        help_text="Visible in student complaint history timeline."
    )

    class Meta:
        model = Complaint
        fields = [
            'status', 'priority', 'assigned_to', 'assigned_department',
            'is_safety_flagged', 'resolution_description', 'admin_notes'
        ]
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
            'assigned_department': forms.Select(attrs={'class': 'form-select'}),
            'is_safety_flagged': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'resolution_description': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4, 
                'placeholder': 'Official resolution summary communicated to the student upon resolving/closing the complaint...'
            }),
            'admin_notes': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4, 
                'placeholder': 'Confidential internal grievance committee notes (strictly private, never visible to student)...'
            }),
        }
