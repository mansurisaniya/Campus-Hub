from django.db import models


class CampusFAQ(models.Model):
    """Admin-managed campus FAQ entries for quick custom answers."""

    title = models.CharField(max_length=200)
    keywords = models.CharField(
        max_length=300,
        help_text='Comma-separated keywords or phrases (e.g. hostel fee, bus route, wifi password).',
    )
    answer = models.TextField()
    is_active = models.BooleanField(default=True)
    priority = models.PositiveIntegerField(default=10, help_text='Higher priority matches first.')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-priority', 'title']
        verbose_name = 'Campus FAQ'
        verbose_name_plural = 'Campus FAQs'

    def __str__(self):
        return self.title


class UnansweredQuery(models.Model):
    """Tracks campus questions that the assistant could not match yet."""

    question = models.CharField(max_length=500, unique=True)
    hit_count = models.PositiveIntegerField(default=1)
    is_resolved = models.BooleanField(default=False)
    first_asked_at = models.DateTimeField(auto_now_add=True)
    last_asked_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-hit_count', '-last_asked_at']
        verbose_name = 'Unanswered Query'
        verbose_name_plural = 'Unanswered Queries'

    def __str__(self):
        return f"{self.question} ({self.hit_count})"
