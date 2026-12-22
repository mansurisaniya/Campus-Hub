from django.db import migrations, transaction

def deactivate_obsolete(apps, schema_editor):
    ComplaintCategory = apps.get_model('grievances', 'ComplaintCategory')
    IssueType = apps.get_model('grievances', 'IssueType')
    allowed_categories = [
        'Classroom & Infrastructure',
        'Examination & Results',
        'Faculty & Teaching',
        'Fees & Scholarships',
        'Website & Technical Issues',
        'Library & Other Facilities',
        'Suggestions / Improvements',
    ]
    # Deactivate categories not in allowed list
    with transaction.atomic():
        ComplaintCategory.objects.exclude(name__in=allowed_categories).filter(is_active=True).update(is_active=False)
        # Deactivate IssueTypes whose category is not allowed (or whose category is now inactive)
        IssueType.objects.filter(category__name__in=allowed_categories, is_active=False).update(is_active=False)  # ensure allowed stay as is
        IssueType.objects.exclude(category__name__in=allowed_categories).filter(is_active=True).update(is_active=False)

def reverse_func(apps, schema_editor):
    # No safe automatic reversal – keep deactivated records as is.
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('grievances', '0002_add_initial_categories_and_issue_types'),
    ]
    operations = [
        migrations.RunPython(deactivate_obsolete, reverse_code=reverse_func),
    ]
