import re
from datetime import date
from decimal import Decimal
from django import forms
from departments.models import Department
from academics.models import Program
from .models import Admission


class AdmissionApplicationForm(forms.ModelForm):
    class Meta:
        model = Admission
        fields = [
            # Section A: Personal Information
            'applicant_name', 'email', 'phone', 'date_of_birth', 'gender', 'address',
            # Section B: Academic Information
            'previous_qualification', 'previous_institution', 'percentage_or_cgpa', 'passing_year',
            # Section C: Program Selection
            'department', 'program', 'academic_year',
            # Section D: Documents
            'marksheet', 'identity_document', 'photograph', 'additional_document'
        ]
        widgets = {
            'applicant_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. John Doe'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'e.g. applicant@example.com'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. +1 555-0199 or 9876543210'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Full residential address with postal code'}),

            'previous_qualification': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Higher Secondary / Bachelor of Science'}),
            'previous_institution': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Cambridge High School / National College'}),
            'percentage_or_cgpa': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '100', 'placeholder': 'e.g. 85.50 or 8.5'}),
            'passing_year': forms.NumberInput(attrs={'class': 'form-control', 'min': '1980', 'max': '2030', 'placeholder': 'e.g. 2025'}),

            'department': forms.Select(attrs={'class': 'form-select', 'id': 'id_department_select'}),
            'program': forms.Select(attrs={'class': 'form-select', 'id': 'id_program_select'}),
            'academic_year': forms.TextInput(attrs={'class': 'form-control', 'value': '2026-2027', 'readonly': 'readonly'}),

            'marksheet': forms.FileInput(attrs={'class': 'form-control'}),
            'identity_document': forms.FileInput(attrs={'class': 'form-control'}),
            'photograph': forms.FileInput(attrs={'class': 'form-control'}),
            'additional_document': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['department'].queryset = Department.objects.filter(is_active=True)
        self.fields['program'].queryset = Program.objects.filter(is_active=True)
        self.fields['marksheet'].required = True
        self.fields['photograph'].required = True

    def clean_applicant_name(self):
        name = self.cleaned_data.get('applicant_name', '').strip()
        if len(name) < 3:
            raise forms.ValidationError("Applicant full name must be at least 3 characters long.")
        if re.search(r'[0-9]', name):
            raise forms.ValidationError("Name cannot contain numeric digits.")
        return name

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            raise forms.ValidationError("Please provide a valid email address.")
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        digits = re.sub(r'[^0-9]', '', phone)
        if len(digits) < 7 or len(digits) > 15:
            raise forms.ValidationError("Phone number must contain between 7 and 15 digits.")
        return phone

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')
        if dob:
            today = date.today()
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            if dob > today:
                raise forms.ValidationError("Date of birth cannot be in the future.")
            if age < 14:
                raise forms.ValidationError("Applicant must be at least 14 years old to apply.")
            if age > 80:
                raise forms.ValidationError("Please check the entered date of birth.")
        return dob

    def clean_percentage_or_cgpa(self):
        val = self.cleaned_data.get('percentage_or_cgpa')
        if val is not None:
            if val < Decimal('0.00') or val > Decimal('100.00'):
                raise forms.ValidationError("Score must be between 0.00 and 100.00 (percentage) or 0.00 and 10.00 (CGPA).")
        return val

    def clean_passing_year(self):
        year = self.cleaned_data.get('passing_year')
        current_year = date.today().year
        if year:
            if year < 1980 or year > current_year + 1:
                raise forms.ValidationError(f"Passing year must be between 1980 and {current_year + 1}.")
        return year

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        program = cleaned_data.get('program')
        academic_year = cleaned_data.get('academic_year')
        department = cleaned_data.get('department')

        if department and program:
            if program.department != department:
                self.add_error('program', f"Selected program does not belong to {department.name}.")

        # Duplicate check: check if an application already exists for this email, program, and cycle
        if email and program and academic_year:
            existing = Admission.objects.filter(
                email__iexact=email,
                program=program,
                academic_year=academic_year
            )
            if self.instance and self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                dup = existing.first()
                raise forms.ValidationError(
                    f"An admission application for '{email}' in program '{program.name}' ({academic_year}) "
                    f"has already been submitted (Application #{dup.application_number}, Status: {dup.status}). "
                    f"Please track your existing application instead of submitting a duplicate."
                )
        return cleaned_data


class AdmissionStatusUpdateForm(forms.ModelForm):
    status_change_reason = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Reason or administrative comments for this status update...'}),
        required=False,
        help_text="Provide internal reasoning or note to applicant regarding missing documents/decision."
    )

    class Meta:
        model = Admission
        fields = ['status', 'admin_remarks']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'admin_remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Official administrative remarks...'}),
        }


class PublicApplicationTrackForm(forms.Form):
    application_number = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. ADM-2026-00001'})
    )
    verification_factor = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter Date of Birth (YYYY-MM-DD) or Registered Email'
        }),
        help_text="Required verification factor to securely verify ownership."
    )
