from django.db import models, transaction
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from departments.models import Department
from .validators import validate_event_poster
from accounts.models import StudentProfile


class Event(models.Model):
    """
    Represents a university event (seminar, workshop, cultural fest, etc.).
    Created and managed by faculty/admin through Django Admin.
    Student-facing views will be added in Phase 6.2+.
    """

    CATEGORY_CHOICES = (
        ('Seminar',     'Seminar'),
        ('Workshop',    'Workshop'),
        ('Technical',   'Technical'),
        ('Cultural',    'Cultural'),
        ('Sports',      'Sports'),
        ('Competition', 'Competition'),
        ('Other',       'Other'),
    )

    STATUS_CHOICES = (
        ('Draft',      'Draft'),
        ('Published',  'Published'),
        ('Cancelled',  'Cancelled'),
    )

    # ── Core Information ──────────────────────────────────────
    title = models.CharField(
        max_length=250,
        help_text="Full title of the event. Must not be empty."
    )
    description = models.TextField(
        help_text="Detailed description of the event, agenda, speakers, etc."
    )
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='Seminar',
        db_index=True,
    )
    poster = models.ImageField(
        upload_to='events/posters/',
        blank=True,
        null=True,
        validators=[validate_event_poster],
        help_text="Optional event poster/banner. Formats: JPG, PNG, WEBP. Max 5 MB."
    )

    # ── Venue & Schedule ──────────────────────────────────────
    venue = models.CharField(
        max_length=300,
        help_text="Physical or virtual venue / meeting link."
    )
    start_datetime = models.DateTimeField(
        help_text="Event start date and time."
    )
    end_datetime = models.DateTimeField(
        help_text="Event end date and time. Must be after start date and time."
    )
    registration_deadline = models.DateTimeField(
        blank=True,
        null=True,
        help_text="Optional: Last date and time for registrations. Must be on or before event start time."
    )

    # ── Capacity ──────────────────────────────────────────────
    max_capacity = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Optional: Maximum number of participants. Leave blank for unlimited."
    )

    # ── Organizer & Department ────────────────────────────────
    organizer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='organized_events',
        help_text="Faculty/Admin user responsible for this event."
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='events',
        help_text="Optional: Associated department."
    )

    # ── Status & Timestamps ───────────────────────────────────
    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default='Draft',
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ─────────────────────────────────────────────────────────
    class Meta:
        ordering = ['start_datetime']
        verbose_name = 'Event'
        verbose_name_plural = 'Events'
        indexes = [
            models.Index(fields=['start_datetime']),
            models.Index(fields=['status', 'start_datetime']),
            models.Index(fields=['category']),
        ]

    def __str__(self):
        return f"[{self.category}] {self.title} — {self.start_datetime.strftime('%d %b %Y, %I:%M %p')}"

    # ── Server-side Validation ────────────────────────────────
    def clean(self):
        errors = {}

        # 1. Title must not be blank (extra guard beyond CharField)
        if not self.title or not self.title.strip():
            errors['title'] = "Event title must not be empty."

        # 2. End datetime must be after start datetime
        if self.start_datetime and self.end_datetime:
            if self.end_datetime <= self.start_datetime:
                errors['end_datetime'] = (
                    "End date and time must be later than start date and time."
                )

        # 3. Registration deadline must not be after event start time
        if self.registration_deadline and self.start_datetime:
            if self.registration_deadline > self.start_datetime:
                errors['registration_deadline'] = (
                    "Registration deadline must not be later than the event start time."
                )

        # 4. max_capacity must be positive (PositiveIntegerField blocks 0 and
        #    negative at DB level, but we add an explicit message)
        if self.max_capacity is not None and self.max_capacity < 1:
            errors['max_capacity'] = (
                "Participant capacity must be a positive number (at least 1)."
            )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # Always run full_clean so model-level validation fires on save too
        self.full_clean()
        super().save(*args, **kwargs)

    # ── Helper Properties ─────────────────────────────────────
    @property
    def is_upcoming(self):
        return self.start_datetime > timezone.now()

    @property
    def is_ongoing(self):
        now = timezone.now()
        return self.start_datetime <= now <= self.end_datetime

    @property
    def is_past(self):
        return self.end_datetime < timezone.now()

    @property
    def duration_hours(self):
        delta = self.end_datetime - self.start_datetime
        return round(delta.total_seconds() / 3600, 1)

    @property
    def registration_open(self):
        if self.registration_deadline:
            return timezone.now() <= self.registration_deadline
        return self.is_upcoming


# ── Event Registration Model ────────────────────────────────────────
class EventRegistration(models.Model):
    """Links a student (via StudentProfile) to an Event.
    Enforces a unique registration per student-event pair and tracks status.
    """

    STATUS_CHOICES = (
        ('Registered', 'Registered'),
        ('Cancelled', 'Cancelled'),
    )

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='event_registrations')
    registration_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='Registered')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('event', 'student')
        ordering = ['-registration_date']
        indexes = [
            models.Index(fields=['event', 'student']),
        ]
        verbose_name = 'Event Registration'
        verbose_name_plural = 'Event Registrations'

    def __str__(self):
        return f"{self.student} → {self.event.title} ({self.status})"

    def clean(self):
        """Validate registration business rules.
        - Event must be Published.
        - Registration deadline must be in future (if set).
        - Event must not have ended.
        - Capacity must not be exceeded.
        """
        errors = {}
        now = timezone.now()

        if self.event.status != 'Published':
            errors['event'] = 'Cannot register for an event that is not published.'

        if self.event.registration_deadline and now > self.event.registration_deadline:
            errors['event'] = 'Registration deadline has passed.'

        if now > self.event.end_datetime:
            errors['event'] = 'Event has already ended.'

        if self.event.max_capacity is not None:
            active_count = EventRegistration.objects.filter(event=self.event, status='Registered').exclude(pk=self.pk).count()
            if active_count >= self.event.max_capacity:
                errors['event'] = 'Event capacity has been reached.'

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self.full_clean()
            super().save(*args, **kwargs)
