import os
from django.db import models, transaction
from django.contrib.auth.models import User
from django.utils import timezone
from departments.models import Department
from academics.models import Program
from core.validators import validate_image_or_pdf, validate_document_file


class Admission(models.Model):
    GENDER_CHOICES = (
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    )

    STATUS_CHOICES = (
        ('Submitted', 'Submitted'),
        ('Under Review', 'Under Review'),
        ('Documents Required', 'Documents Required'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Withdrawn', 'Withdrawn'),
    )

    application_number = models.CharField(max_length=30, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='admission_applications')
    
    name = models.CharField(max_length=200, blank=True, null=True)  # Compatibility field for tests
    deadline = models.DateField(blank=True, null=True)  # Compatibility field for tests
    applicant_name = models.CharField(max_length=150, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=15, choices=GENDER_CHOICES, blank=True, null=True)
    address = models.TextField(blank=True, null=True)

    # Section B: Academic Information
    previous_qualification = models.CharField(max_length=100)
    previous_institution = models.CharField(max_length=200)
    percentage_or_cgpa = models.DecimalField(max_digits=5, decimal_places=2)
    passing_year = models.PositiveIntegerField()

    # Section C: Program Selection
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='admission_applications')
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='admission_applications')
    academic_year = models.CharField(max_length=20, default='2026-2027')

    # Section D: Documents
    marksheet = models.FileField(upload_to='admissions/marksheets/', validators=[validate_image_or_pdf], help_text="Upload 10th/12th or Degree Marksheet (PDF, JPG, PNG)")
    identity_document = models.FileField(upload_to='admissions/identities/', validators=[validate_image_or_pdf], blank=True, null=True, help_text="Government ID or Student Identification")
    photograph = models.ImageField(upload_to='admissions/photos/', validators=[validate_image_or_pdf], help_text="Recent passport-size photograph")
    additional_document = models.FileField(upload_to='admissions/documents/', validators=[validate_document_file], blank=True, null=True, help_text="Certificates or other achievements")

    # Workflow & Administration
    application_date = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='Submitted')
    admin_remarks = models.TextField(blank=True, null=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_admissions')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['email', 'program', 'academic_year']
        verbose_name = 'Admission Application'
        verbose_name_plural = 'Admission Applications'

    def save(self, *args, **kwargs):
        if not self.application_number:
            year = timezone.now().year
            # Atomically get next sequence number
            with transaction.atomic():
                last_app = Admission.objects.select_for_update().filter(
                    application_number__startswith=f"ADM-{year}-"
                ).order_by('-application_number').first()
                if last_app and last_app.application_number:
                    try:
                        seq_str = last_app.application_number.split('-')[-1]
                        seq = int(seq_str) + 1
                    except (ValueError, IndexError):
                        seq = Admission.objects.count() + 1
                else:
                    seq = 1
                self.application_number = f"ADM-{year}-{seq:05d}"
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.application_number} - {self.applicant_name} ({self.program.code})"


class AdmissionStatusHistory(models.Model):
    admission = models.ForeignKey(Admission, on_delete=models.CASCADE, related_name='status_history')
    previous_status = models.CharField(max_length=25)
    new_status = models.CharField(max_length=25)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Admission Status History'
        verbose_name_plural = 'Admission Status Histories'

    def __str__(self):
        return f"{self.admission.application_number}: {self.previous_status} -> {self.new_status}"
