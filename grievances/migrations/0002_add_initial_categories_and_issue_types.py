from django.db import migrations, transaction


def create_categories_and_issue_types(apps, schema_editor):
    ComplaintCategory = apps.get_model('grievances', 'ComplaintCategory')
    IssueType = apps.get_model('grievances', 'IssueType')
    # Mapping of categories to issue type names
    category_issue_map = {
        'Classroom & Infrastructure': [
            'Air Conditioning / Ventilation Issue',
            'Electrical Problem (Wiring, Outlets)',
            'Broken furniture',
            'Classroom Furniture Damaged',
            'Classroom projector not working',
            'Laboratory Equipment Malfunction',
            'Leakage / Water Damage',
            'Projector / Display Equipment Not Working',
            'Ramp / Accessibility Concern',
            'Washroom / Sanitation Issue',
            'Water logging / leak',
        ],
        'Examination & Results': [
            'Exam schedule conflict',
            'Hall ticket not issued',
            'Incorrect results published',
            'Malpractice allegation dispute',
            'Re-evaluation not processed',
        ],
        'Faculty & Teaching': [
            'Faculty Absenteeism',
            'Harassment by Faculty',
            'Ignoring student queries',
            'Unprofessional Behaviour',
            'Favouritism / Discrimination',
            'Lack of Responsiveness',
        ],
        'Fees & Scholarships': [
            'Fee Refund Not Processed',
            'Fee receipt not issued',
            'Financial aid dispute',
            'Incorrect Fee Charged',
            'Scholarship Issue',
            'Scholarship disbursement delayed',
            'Transparency in Fee Structure',
        ],
        'Website & Technical Issues': [
            'Campus Internet Unavailable / Slow',
            'Campus WiFi not working',
            'CampusHub Portal Access Issue',
            'Computer Lab System Not Working',
            'Data privacy concern on portal',
            'LMS / Digital Resource Access Problem',
            'Online submission not working',
            'Unauthorized Account Access Suspicion',
        ],
        'Library & Other Facilities': [
            'Book Availability Issue',
            'E-resource / online journal access issue',
            'Incorrect fine charged',
            'Library Facilities Condition',
            'Library Staff Misconduct',
            'Library access card problem',
            'Required textbook unavailable',
            'Dirty classrooms or corridors',
            'Washroom Hygiene Problem',
            'Garbage Not Cleared Regularly',
        ],
        'Suggestions / Improvements': [
            'Better library facilities',
            'Additional lab equipment',
            'Improved campus cleanliness',
            'More workshops/seminars',
            'Improved placement activities',
        ],
    }
    with transaction.atomic():
        for cat_name, issue_names in category_issue_map.items():
            category, _ = ComplaintCategory.objects.get_or_create(name=cat_name, defaults={
                'description': f'Auto‑created category for {cat_name}',
                'icon': 'bi-card-list',
                'is_active': True,
            })
            for issue_name in issue_names:
                IssueType.objects.get_or_create(
                    category=category,
                    name=issue_name,
                    defaults={
                        'suggested_priority': 'Low',
                        'is_safety_related': False,
                        'is_active': True,
                    }
                )


def reverse_func(apps, schema_editor):
    # Defensive: do not delete existing records, just leave them
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('grievances', '0001_initial'),
    ]
    operations = [
        migrations.RunPython(create_categories_and_issue_types, reverse_code=reverse_func),
    ]
