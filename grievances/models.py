import os
from django.db import models, transaction
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from departments.models import Department
from accounts.models import StudentProfile
from core.validators import validate_document_file


class ComplaintCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    icon = models.CharField(max_length=50, default='bi-exclamation-circle')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Complaint Category'
        verbose_name_plural = 'Complaint Categories'

    def __str__(self):
        return self.name


class IssueType(models.Model):
    PRIORITY_CHOICES = (
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Critical', 'Critical'),
    )

    category = models.ForeignKey(ComplaintCategory, on_delete=models.CASCADE, related_name='issue_types')
    name = models.CharField(max_length=150)
    suggested_priority = models.CharField(max_length=15, choices=PRIORITY_CHOICES, default='Medium')
    is_safety_related = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['category', 'name']
        unique_together = ['category', 'name']
        verbose_name = 'Issue Type'
        verbose_name_plural = 'Issue Types'

    def __str__(self):
        return f"{self.category.name} -> {self.name}"


class Complaint(models.Model):
    STATUS_CHOICES = (
        ('Submitted', 'Submitted'),
        ('Under Review', 'Under Review'),
        ('More Information Required', 'More Information Required'),
        ('Assigned', 'Assigned'),
        ('In Progress', 'In Progress'),
        ('Resolved', 'Resolved'),
        ('Closed', 'Closed'),
        ('Rejected', 'Rejected'),
    )

    PRIORITY_CHOICES = (
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Critical', 'Critical'),
    )

    complaint_number = models.CharField(max_length=30, unique=True, editable=False)
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='complaints')
    category = models.ForeignKey(ComplaintCategory, on_delete=models.PROTECT, related_name='complaints')
    issue_type = models.ForeignKey(IssueType, on_delete=models.PROTECT, related_name='complaints')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='related_complaints')
    location = models.CharField(max_length=200, help_text="Specific classroom, lab, floor, or building")
    subject = models.CharField(max_length=200)
    description = models.TextField(help_text="Detailed explanation of the issue (20-1000 characters)")
    incident_date = models.DateField(help_text="Date when the incident or problem occurred")
    attachment = models.FileField(upload_to='grievances/attachments/', validators=[validate_document_file], blank=True, null=True)

    status = models.CharField(max_length=35, choices=STATUS_CHOICES, default='Submitted')
    priority = models.CharField(max_length=15, choices=PRIORITY_CHOICES, default='Medium')

    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_complaints')
    assigned_department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_department_complaints')
    
    admin_notes = models.TextField(blank=True, null=True, help_text="Strictly confidential internal notes for grievance committee only")
    resolution_description = models.TextField(blank=True, null=True, help_text="Final resolution details communicated to the student")

    is_anonymous_to_assigned_staff = models.BooleanField(
        default=False, 
        help_text="Mask identity from operational staff assigned to fix this issue (identity remains visible to committee)"
    )
    is_safety_flagged = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Student Complaint'
        verbose_name_plural = 'Student Complaints & Grievances'

    def clean(self):
        super().clean()
        # Validate incident date is not in the future
        if self.incident_date and self.incident_date > timezone.now().date():
            raise ValidationError({'incident_date': 'Incident date cannot be in the future.'})
        # Validate description length constraints
        if self.description and len(self.description.strip()) < 20:
            raise ValidationError({'description': 'Description must contain at least 20 meaningful characters.'})
        if self.description and len(self.description) > 1000:
            raise ValidationError({'description': 'Description cannot exceed 1,000 characters.'})
        # Safely validate that the selected issue_type belongs to the chosen category.
        # Use the underlying foreign‑key ids to avoid triggering RelatedObjectDoesNotExist when the
        # relation is not set (e.g., during form validation before the field is required).
        if self.issue_type_id and self.category_id:
            from .models import IssueType  # local import to avoid circular reference issues
            try:
                issue = IssueType.objects.get(pk=self.issue_type_id)
                if issue.category_id != self.category_id:
                    raise ValidationError({
                        'issue_type': f"Selected issue type does not belong to category '{self.category.name}'."
                    })
            except IssueType.DoesNotExist:
                # If the issue_type does not exist, let the field validation handle it.
                pass

    def save(self, *args, **kwargs):
        if not self.complaint_number:
            year = timezone.now().year
            with transaction.atomic():
                last_cmp = Complaint.objects.select_for_update().filter(
                    complaint_number__startswith=f"CMP-{year}-"
                ).order_by('-complaint_number').first()
                if last_cmp and last_cmp.complaint_number:
                    try:
                        seq_str = last_cmp.complaint_number.split('-')[-1]
                        seq = int(seq_str) + 1
                    except (ValueError, IndexError):
                        seq = Complaint.objects.count() + 1
                else:
                    seq = 1
                self.complaint_number = f"CMP-{year}-{seq:05d}"
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.complaint_number} - {self.subject} ({self.status})"


class ComplaintStatusHistory(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='status_history')
    previous_status = models.CharField(max_length=35)
    new_status = models.CharField(max_length=35)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    remarks = models.TextField(blank=True, null=True)
    is_internal_only = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Complaint Status History'
        verbose_name_plural = 'Complaint Status Histories'

    def __str__(self):
        return f"{self.complaint.complaint_number}: {self.previous_status} -> {self.new_status}"


class ComplaintFollowUp(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='followups')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    attachment = models.FileField(upload_to='grievances/followups/', validators=[validate_document_file], blank=True, null=True)
    is_from_student = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Complaint Follow-up'
        verbose_name_plural = 'Complaint Follow-ups'

    def __str__(self):
        return f"Follow-up on {self.complaint.complaint_number} by {self.sender.username}"
