from django.core.management.base import BaseCommand
from grievances.models import ComplaintCategory, IssueType


SEED_DATA = [
    {
        'name': 'Academic',
        'icon': 'bi-journal-text',
        'description': 'Issues related to academic content, teaching quality, syllabus, and evaluations.',
        'issues': [
            ('Incomplete Syllabus Coverage', 'Medium', False),
            ('Unfair Marks / Grading Discrepancy', 'High', False),
            ('Unavailability of Study Materials', 'Medium', False),
            ('Teaching Quality Concern', 'Medium', False),
            ('Biased Evaluation', 'High', False),
            ('Examination Irregularity', 'High', False),
            ('Result Discrepancy', 'High', False),
        ],
    },
    {
        'name': 'Faculty Related',
        'icon': 'bi-person-badge',
        'description': 'Complaints against faculty misconduct, absenteeism, or professional behavior.',
        'issues': [
            ('Faculty Absenteeism', 'Medium', False),
            ('Unprofessional Behaviour', 'High', False),
            ('Harassment by Faculty', 'Critical', True),
            ('Lack of Responsiveness', 'Low', False),
            ('Favouritism / Discrimination', 'High', False),
        ],
    },
    {
        'name': 'Infrastructure',
        'icon': 'bi-building-gear',
        'description': 'Issues related to campus facilities, classrooms, labs, and physical infrastructure.',
        'issues': [
            ('Projector / Display Equipment Not Working', 'Medium', False),
            ('Classroom Furniture Damaged', 'Low', False),
            ('Air Conditioning / Ventilation Issue', 'Medium', False),
            ('Electrical Problem (Wiring, Outlets)', 'High', True),
            ('Laboratory Equipment Malfunction', 'High', False),
            ('Leakage / Water Damage', 'High', True),
            ('Washroom / Sanitation Issue', 'Medium', False),
            ('Ramp / Accessibility Concern', 'Medium', False),
        ],
    },
    {
        'name': 'IT & Technology',
        'icon': 'bi-laptop',
        'description': 'Issues with campus internet, computer labs, learning management systems, and digital resources.',
        'issues': [
            ('Campus Internet Unavailable / Slow', 'Medium', False),
            ('Computer Lab System Not Working', 'Medium', False),
            ('CampusHub Portal Access Issue', 'High', False),
            ('LMS / Digital Resource Access Problem', 'High', False),
            ('Unauthorized Account Access Suspicion', 'Critical', True),
        ],
    },
    {
        'name': 'Library',
        'icon': 'bi-book',
        'description': 'Complaints related to library resources, staff, and access.',
        'issues': [
            ('Book Availability Issue', 'Low', False),
            ('Library Staff Misconduct', 'Medium', False),
            ('Online Journal / Digital Access Problem', 'Medium', False),
            ('Library Facilities Condition', 'Low', False),
        ],
    },
    {
        'name': 'Transport',
        'icon': 'bi-bus-front',
        'description': 'Issues regarding campus shuttle, bus services, and transportation.',
        'issues': [
            ('Bus Route / Schedule Discrepancy', 'Medium', False),
            ('Driver Behaviour Concern', 'High', True),
            ('Overcrowding on Bus', 'Medium', False),
            ('Vehicle Safety Concern', 'Critical', True),
        ],
    },
    {
        'name': 'Cleanliness & Hygiene',
        'icon': 'bi-trash3',
        'description': 'Concerns about campus hygiene, waste management, and cleanliness.',
        'issues': [
            ('Unclean Classroom / Premises', 'Medium', False),
            ('Washroom Hygiene Problem', 'High', False),
            ('Garbage Not Cleared Regularly', 'Medium', False),
            ('Food Area Sanitation Issue', 'High', True),
        ],
    },
    {
        'name': 'Fees & Finance',
        'icon': 'bi-currency-dollar',
        'description': 'Complaints about fee structures, payment processes, and financial disputes.',
        'issues': [
            ('Incorrect Fee Charged', 'High', False),
            ('Fee Refund Not Processed', 'High', False),
            ('Scholarship Issue', 'High', False),
            ('Transparency in Fee Structure', 'Medium', False),
        ],
    },
    {
        'name': 'Student Services',
        'icon': 'bi-person-workspace',
        'description': 'Issues regarding hostel, mess, health, counseling, and student support services.',
        'issues': [
            ('Hostel / Accommodation Problem', 'High', False),
            ('Mess / Canteen Quality Issue', 'Medium', False),
            ('Health / Medical Service Concern', 'High', True),
            ('Mental Health / Counseling Access', 'High', True),
            ('Administrative Delay', 'Medium', False),
            ('Unfair Disciplinary Action', 'High', False),
        ],
    },
    {
        'name': 'Other',
        'icon': 'bi-three-dots-vertical',
        'description': 'Any other complaint that does not fit the above categories.',
        'issues': [
            ('General Concern', 'Low', False),
            ('Suggestion / Feedback', 'Low', False),
            ('Safety Hazard (Unclassified)', 'Critical', True),
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed the database with Complaint Categories and Issue Types for Phase 5 grievances.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('Seeding Complaint Categories and Issue Types...'))

        created_cats = 0
        created_issues = 0
        skipped_cats = 0
        skipped_issues = 0

        for cat_data in SEED_DATA:
            cat, cat_created = ComplaintCategory.objects.get_or_create(
                name=cat_data['name'],
                defaults={
                    'description': cat_data['description'],
                    'icon': cat_data['icon'],
                    'is_active': True,
                }
            )

            if cat_created:
                created_cats += 1
                self.stdout.write(f'  [+] Category created: {cat.name}')
            else:
                skipped_cats += 1
                self.stdout.write(f'  [~] Category already exists: {cat.name}')

            for issue_name, priority, is_safety in cat_data['issues']:
                issue, issue_created = IssueType.objects.get_or_create(
                    category=cat,
                    name=issue_name,
                    defaults={
                        'suggested_priority': priority,
                        'is_safety_related': is_safety,
                        'is_active': True,
                    }
                )
                if issue_created:
                    created_issues += 1
                else:
                    skipped_issues += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nSeed complete! '
            f'Categories: {created_cats} created, {skipped_cats} skipped | '
            f'Issue Types: {created_issues} created, {skipped_issues} skipped'
        ))
