from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, MinValueValidator
from django.utils import timezone
from django.conf import settings
from departments.models import Department


class Company(models.Model):
    """Simple company representation for placement opportunities."""
    name = models.CharField(max_length=200, unique=True, help_text="Company name.")
    website = models.URLField(blank=True, null=True, help_text="Official website URL.")
    logo = models.ImageField(
        upload_to='placements/company_logos/',
        blank=True,
        null=True,
        help_text="Company logo image (optional).",
    )

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        verbose_name = 'Company'
        verbose_name_plural = 'Companies'


class Opportunity(models.Model):
    """Placement / Internship / Job opportunity model."""
    # Choice definitions
    TYPE_CHOICES = (
        ('Internship', 'Internship'),
        ('Full-Time', 'Full-Time Job'),
        ('Part-Time', 'Part-Time Job'),
    )
    WORK_MODE_CHOICES = (
        ('On-site', 'On-site'),
        ('Hybrid', 'Hybrid'),
        ('Remote', 'Remote'),
    )
    STATUS_CHOICES = (
        ('Draft', 'Draft'),
        ('Published', 'Published'),
        ('Closed', 'Closed'),
    )

    title = models.CharField(max_length=250, help_text='Opportunity title')
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='opportunities')
    opportunity_type = models.CharField(max_length=20, choices=TYPE_CHOICES, help_text='Type of opportunity')
    description = models.TextField(help_text='Job description and responsibilities')
    required_skills = models.TextField(help_text='Comma‑separated list of required skills')
    eligibility_criteria = models.TextField(help_text='Eligibility criteria for students')
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='opportunities',
        help_text='Target department or program (optional)')
    work_location = models.CharField(max_length=200, help_text='Work location')
    work_mode = models.CharField(max_length=10, choices=WORK_MODE_CHOICES, help_text='Work mode')
    opening_date = models.DateField(blank=True, null=True, help_text='Application opening date (optional)')
    deadline = models.DateField(help_text='Application deadline')
    salary = models.CharField(max_length=100, blank=True, null=True, help_text='Salary / stipend information (optional)')
    openings = models.PositiveIntegerField(blank=True, null=True, validators=[MinValueValidator(1)], help_text='Number of openings (optional)')
    application_url = models.URLField(blank=True, null=True, help_text='External application URL (optional)')
    application_instructions = models.TextField(blank=True, null=True, help_text='Instructions for applying (optional)')
    logo = models.ImageField(upload_to='placements/opportunity_logos/', blank=True, null=True, help_text='Opportunity logo (optional)')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['deadline']
        verbose_name = 'Opportunity'
        verbose_name_plural = 'Opportunities'
        indexes = [
            models.Index(fields=['deadline']),
            models.Index(fields=['status']),
            models.Index(fields=['opportunity_type']),
            models.Index(fields=['work_mode']),
        ]

    def __str__(self):
        return f"{self.title} – {self.company.name}"

    def clean(self):
        """Validate business rules for the opportunity."""
        errors = {}
        if not self.title:
            errors['title'] = 'Title is required.'
        if not self.company:
            errors['company'] = 'Company is required.'
        if not self.description:
            errors['description'] = 'Job description is required.'
        if not self.eligibility_criteria:
            errors['eligibility_criteria'] = 'Eligibility criteria are required.'
        if self.opening_date and self.deadline:
            if self.deadline < self.opening_date:
                errors['deadline'] = 'Deadline cannot be earlier than opening date.'
        if self.openings is not None and self.openings < 1:
            errors['openings'] = 'Number of openings must be at least 1.'
        if self.application_url:
            validator = URLValidator()
            try:
                validator(self.application_url)
            except ValidationError:
                errors['application_url'] = 'Invalid URL for application.'
        if self.logo and hasattr(self.logo, 'size'):
            max_kb = 5 * 1024
            if self.logo.size > max_kb * 1024:
                errors['logo'] = 'Logo file size must be under 5 MB.'
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self.full_clean()
            super().save(*args, **kwargs)


    # Application model removed as part of Phase 7.3 removal
