import os
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from departments.models import Department
from .validators import validate_document_file


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact Message'
        verbose_name_plural = 'Contact Messages'

    def __str__(self):
        return f"{self.subject} from {self.name} ({self.email})"


class Notice(models.Model):
    CATEGORY_CHOICES = (
        ('Academic', 'Academic'),
        ('Examination', 'Examination'),
        ('Admission', 'Admission'),
        ('Scholarship', 'Scholarship'),
        ('Placement', 'Placement'),
        ('Event', 'Event'),
        ('General', 'General'),
    )

    PRIORITY_CHOICES = (
        ('Low', 'Low'),
        ('Normal', 'Normal'),
        ('High', 'High'),
        ('Urgent', 'Urgent'),
    )

    title = models.CharField(max_length=250)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='General')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='notices')
    priority = models.CharField(max_length=15, choices=PRIORITY_CHOICES, default='Normal')
    publication_date = models.DateField(default=timezone.now)
    expiry_date = models.DateField(null=True, blank=True)
    attachment = models.FileField(upload_to='notices/', validators=[validate_document_file], blank=True, null=True)
    is_published = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_notices')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-publication_date', '-created_at']
        verbose_name = 'Notice & Circular'
        verbose_name_plural = 'Notices & Circulars'

    def __str__(self):
        return f"[{self.category}] {self.title} ({self.priority})"

    @property
    def is_expired(self):
        if self.expiry_date:
            return self.expiry_date < timezone.now().date()
        return False


class AcademicCalendarEvent(models.Model):
    EVENT_TYPE_CHOICES = (
        ('Semester Start', 'Semester Start'),
        ('Semester End', 'Semester End'),
        ('Examination', 'Examination'),
        ('Holiday', 'Holiday'),
        ('Registration Deadline', 'Registration Deadline'),
        ('Academic Activity', 'Academic Activity'),
        ('Other', 'Other'),
    )

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    event_type = models.CharField(max_length=30, choices=EVENT_TYPE_CHOICES, default='Academic Activity')
    start_date = models.DateField()
    end_date = models.DateField()
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='calendar_events')
    program = models.ForeignKey('academics.Program', on_delete=models.SET_NULL, null=True, blank=True, related_name='calendar_events')
    is_published = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_calendar_events')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_date', 'end_date']
        verbose_name = 'Academic Calendar Event'
        verbose_name_plural = 'Academic Calendar Events'

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date cannot be earlier than start date.'})

    def __str__(self):
        return f"{self.title} ({self.start_date} to {self.end_date})"


class Document(models.Model):
    CATEGORY_CHOICES = (
        ('Syllabus', 'Syllabus'),
        ('Academic Regulations', 'Academic Regulations'),
        ('University Forms', 'University Forms'),
        ('Admission Guidelines', 'Admission Guidelines'),
        ('Examination Guidelines', 'Examination Guidelines'),
        ('Academic Calendar', 'Academic Calendar'),
        ('Official Circulars', 'Official Circulars'),
        ('Other', 'Other'),
    )

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, default='University Forms')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    file = models.FileField(upload_to='documents/', validators=[validate_document_file])
    file_size = models.CharField(max_length=30, blank=True, null=True)
    is_published = models.BooleanField(default=True)
    is_restricted = models.BooleanField(default=False, help_text="Restricted to logged-in students and faculty only")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='uploaded_documents')
    downloads_count = models.PositiveIntegerField(default=0)
    upload_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-upload_date']
        verbose_name = 'University Document'
        verbose_name_plural = 'Digital Document Center'

    def save(self, *args, **kwargs):
        if self.file and hasattr(self.file, 'size') and not self.file_size:
            size_bytes = self.file.size
            if size_bytes >= 1024 * 1024:
                self.file_size = f"{size_bytes / (1024 * 1024):.2f} MB"
            else:
                self.file_size = f"{size_bytes / 1024:.1f} KB"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.category})"

class ContentBlock(models.Model):
    TOPIC_CHOICES = (
        ('fees', 'Fees & Payments'),
        ('facilities', 'Campus Facilities'),
        ('library', 'Library Information'),
        ('rules', 'Rules & Regulations'),
        ('news', 'Achievements & University News'),
    )
    title = models.CharField(max_length=200)
    topic = models.CharField(max_length=20, choices=TOPIC_CHOICES, unique=True)
    body = models.TextField(help_text='Plain text content shown to users')
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['topic']
        verbose_name = 'Content Block'
        verbose_name_plural = 'Content Blocks'

    def __str__(self):
        return f"{self.get_topic_display()} – {self.title}"
