import os
import random
from datetime import timedelta, datetime
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.files import File
from accounts.models import UserProfile, StudentProfile, FacultyProfile
from departments.models import Department
from academics.models import Program, Subject, StudyMaterial, Scholarship
from events.models import Event, EventRegistration
from grievances.models import ComplaintCategory, IssueType, Complaint
from placements.models import Company, Opportunity
from core.models import Notice, AcademicCalendarEvent, ContactMessage

DEMO_MEDIA_ROOT = os.path.join('static', 'demo')

def get_demo_file(filename):
    path = os.path.join(DEMO_MEDIA_ROOT, filename)
    return File(open(path, 'rb'))

class Command(BaseCommand):
    help = 'Populate the database with realistic demo data (idempotent)'

    def handle(self, *args, **options):
        self.stdout.write('Starting demo data seeding...')
        self.create_departments()
        self.create_programs()
        self.create_subjects()
        self.create_users_and_profiles()
        self.create_scholarships()
        self.create_study_materials()
        self.create_events()
        self.create_event_registrations()
        self.create_complaint_categories_and_issues()
        self.create_complaints()
        self.create_companies_and_opportunities()
        self.create_notices()
        self.create_academic_calendar_events()
        self.create_contact_messages()
        self.stdout.write(self.style.SUCCESS('Demo data seeding completed.'))

    def create_departments(self):
        for i in range(1, 11):
            Department.objects.get_or_create(
                code=f'DEP{i:02d}',
                defaults={
                    'name': f'Department {i}',
                    'description': f'Description for Department {i}',
                    'head_of_department': f'Dr. Head {i}',
                    'email': f'dep{i}@university.edu',
                    'phone': f'+911234567{i:02d}',
                    'location': f'Building {i}',
                    'established_year': 2000 + i,
                },
            )
        self.stdout.write('Departments created/ensured.')

    def create_programs(self):
        for i in range(1, 11):
            dept = Department.objects.get(code=f'DEP{i:02d}')
            Program.objects.get_or_create(
                code=f'PRG{i:03d}',
                defaults={
                    'name': f'Program {i}',
                    'department': dept,
                    'degree_type': 'UG' if i % 2 else 'PG',
                    'duration': '3 Years' if i % 2 else '2 Years',
                    'description': f'Program {i} description.',
                    'eligibility': f'Eligibility for Program {i}',
                    'fees': 50000 + i * 1000,
                    'intake': 60 + i,
                },
            )
        self.stdout.write('Programs created/ensured.')

    def create_subjects(self):
        for prog in Program.objects.all()[:10]:
            for j in range(1, 4):
                Subject.objects.get_or_create(
                    code=f'{prog.code[:3]}{j:02d}',
                    defaults={
                        'name': f'Subject {j} of {prog.name}',
                        'program': prog,
                        'semester': j,
                        'credits': 3,
                    },
                )
        self.stdout.write('Subjects created/ensured.')

    def create_users_and_profiles(self):
        User = get_user_model()
        # Students
        for i in range(1, 11):
            username = f'student{i}'
            user, created = User.objects.get_or_create(username=username, defaults={'email': f'student{i}@example.com', 'first_name': f'Student{i}', 'last_name': 'Demo'})
            if created:
                user.set_password('studentpass')
                user.save()
            profile, _ = StudentProfile.objects.get_or_create(
                user=user,
                defaults={
                    'student_id': f'SID2023{i:03d}',
                    'department': Department.objects.order_by('?').first(),
                    'program': Program.objects.order_by('?').first(),
                    'semester': random.randint(1, 8),
                    'admission_year': 2023,
                    'date_of_birth': datetime(2000, random.randint(1,12), random.randint(1,28)).date(),
                    'gender': random.choice(['Male', 'Female']),
                    'enrollment_status': 'Active',
                },
            )
        # Faculty
        for i in range(1, 6):
            username = f'faculty{i}'
            user, created = User.objects.get_or_create(username=username, defaults={'email': f'faculty{i}@example.com', 'first_name': f'Faculty{i}', 'last_name': 'Demo'})
            if created:
                user.set_password('facultypass')
                user.save()
            FacultyProfile.objects.get_or_create(
                user=user,
                defaults={
                    'employee_id': f'EMP{i:04d}',
                    'department': Department.objects.order_by('?').first(),
                    'designation': 'Assistant Professor',
                    'experience': random.randint(1, 15),
                },
            )
        self.stdout.write('Users and profiles created/ensured.')

    def create_scholarships(self):
        scholarships = [
            {
                'name': 'Merit Scholarship',
                'description': 'Awarded to top 10% of students.',
                'eligibility_criteria': 'GPA >= 3.7',
                'amount': 5000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=365)).date(),
                'required_documents': 'Transcript, ID proof',
                'is_active': True,
            },
            {
                'name': 'Need Based Scholarship',
                'description': 'Support for financially challenged students.',
                'eligibility_criteria': 'Family income < $30,000',
                'amount': 3000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=365)).date(),
                'required_documents': 'Income certificate, ID proof',
                'is_active': True,
            },
            {
                'name': 'Women in STEM Scholarship',
                'description': 'Encourages female participation in STEM.',
                'eligibility_criteria': 'Female student in STEM program',
                'amount': 4000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=180)).date(),
                'required_documents': 'ID proof, Academic record',
                'is_active': True,
            },
            {
                'name': 'Minority Scholarship',
                'description': 'Aids students from recognized minority groups.',
                'eligibility_criteria': 'Certificate of minority status',
                'amount': 3500,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=200)).date(),
                'required_documents': 'Minority certificate',
                'is_active': False,
            },
            {
                'name': 'Post‑Graduate Research Scholarship',
                'description': 'Funds research projects for PG students.',
                'eligibility_criteria': 'PG enrollment, research proposal',
                'amount': 8000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=250)).date(),
                'required_documents': 'Research proposal, Supervisor letter',
                'is_active': True,
            },
            {
                'name': 'Sports Excellence Scholarship',
                'description': 'For outstanding athletes.',
                'eligibility_criteria': 'National level representation',
                'amount': 4000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=300)).date(),
                'required_documents': 'Sports certificate, ID proof',
                'is_active': False,
            },
            {
                'name': 'International Student Scholarship',
                'description': 'Supports international student tuition.',
                'eligibility_criteria': 'International enrollment',
                'amount': 6000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=365)).date(),
                'required_documents': 'Passport copy, Visa',
                'is_active': True,
            },
            {
                'name': 'Alumni Contribution Scholarship',
                'description': 'Funded by alumni donations.',
                'eligibility_criteria': 'Open to all students',
                'amount': 2500,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=150)).date(),
                'required_documents': 'Application form',
                'is_active': True,
            },
            {
                'name': 'Community Service Scholarship',
                'description': 'Rewards students with 100+ hours of service.',
                'eligibility_criteria': 'Verified community service record',
                'amount': 3000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=200)).date(),
                'required_documents': 'Service certificates',
                'is_active': True,
            },
            {
                'name': 'Innovation & Startup Scholarship',
                'description': 'For students launching startups.',
                'eligibility_criteria': 'Startup idea and prototype',
                'amount': 7000,
                'opening_date': timezone.now().date(),
                'closing_date': (timezone.now() + timedelta(days=220)).date(),
                'required_documents': 'Pitch deck, Prototype demo',
                'is_active': True,
            },
        ]
        for data in scholarships:
            Scholarship.objects.get_or_create(name=data['name'], defaults=data)
        self.stdout.write('Scholarships created/ensured.')

    def create_study_materials(self):
        demo_file = get_demo_file('demo.pdf')
        for subject in Subject.objects.all()[:10]:
            title = f"{subject.name} Lecture Notes"
            StudyMaterial.objects.get_or_create(
                title=title,
                defaults={
                    'description': f'Comprehensive notes for {subject.name}.',
                    'subject': subject,
                    'faculty': FacultyProfile.objects.order_by('?').first(),
                    'material_type': 'Lecture Notes',
                    'file': demo_file,
                    'is_active': True,
                },
            )
        self.stdout.write('Study materials created/ensured.')

    def create_events(self):
        demo_image = get_demo_file('demo.jpg')
        base = timezone.now()
        categories = ['Seminar', 'Workshop', 'Technical', 'Cultural', 'Sports']
        for i in range(1, 11):
            start = base + timedelta(days=i*5)
            end = start + timedelta(hours=2)
            Event.objects.get_or_create(
                title=f"Event {i}: {random.choice(categories)}",
                defaults={
                    'description': f'Description for event {i}.',
                    'category': random.choice(categories),
                    'venue': f'Auditorium {i}',
                    'start_datetime': start,
                    'end_datetime': end,
                    'registration_deadline': start - timedelta(days=1),
                    'max_capacity': random.choice([None, 50, 100]),
                    'status': 'Published',
                    'poster': demo_image,
                },
            )
        self.stdout.write('Events created/ensured.')

    def create_event_registrations(self):
        students = StudentProfile.objects.all()[:10]
        events = Event.objects.all()[:10]
        for student in students:
            chosen = random.sample(list(events), k=2)
            for ev in chosen:
                EventRegistration.objects.get_or_create(event=ev, student=student)
        self.stdout.write('Event registrations created/ensured.')

    def create_complaint_categories_and_issues(self):
        categories = []
        for i in range(1, 6):
            cat, _ = ComplaintCategory.objects.get_or_create(name=f'Category {i}', defaults={'description': f'Description for category {i}'})
            categories.append(cat)
            for j in range(1, 3):
                IssueType.objects.get_or_create(
                    category=cat,
                    name=f'Issue {i}-{j}',
                    defaults={'suggested_priority': random.choice(['Low', 'Medium', 'High']), 'is_safety_related': False},
                )
        self.stdout.write('Complaint categories and issue types ensured.')

    def create_complaints(self):
        demo_file = get_demo_file('demo.pdf')
        students = StudentProfile.objects.all()[:10]
        categories = list(ComplaintCategory.objects.all())
        for i, student in enumerate(students, start=1):
            cat = random.choice(categories)
            issue = cat.issue_types.order_by('?').first()
            Complaint.objects.get_or_create(
                student=student,
                defaults={
                    'category': cat,
                    'issue_type': issue,
                    'department': Department.objects.order_by('?').first(),
                    'location': f'Room {i*10}',
                    'subject': f'Issue subject {i}',
                    'description': f'Detailed description of complaint {i} with sufficient length.',
                    'incident_date': timezone.now().date() - timedelta(days=random.randint(1,30)),
                    'attachment': demo_file,
                    'priority': random.choice(['Low', 'Medium', 'High', 'Critical']),
                    'status': 'Submitted',
                },
            )
        self.stdout.write('Complaints created/ensured.')

    def create_companies_and_opportunities(self):
        demo_logo = get_demo_file('demo.jpg')
        for i in range(1, 6):
            Company.objects.get_or_create(
                name=f'Company {i}',
                defaults={'website': f'https://company{i}.com', 'logo': demo_logo},
            )
        companies = list(Company.objects.all())
        for i in range(1, 11):
            comp = random.choice(companies)
            Opportunity.objects.get_or_create(
                title=f'Opportunity {i} at {comp.name}',
                defaults={
                    'company': comp,
                    'opportunity_type': random.choice(['Internship', 'Full-Time', 'Part-Time']),
                    'description': f'Job description for opportunity {i}.',
                    'required_skills': 'Python, Django, SQL',
                    'eligibility_criteria': '2nd year onward',
                    'department': Department.objects.order_by('?').first(),
                    'work_location': 'City Campus',
                    'work_mode': random.choice(['On-site', 'Hybrid', 'Remote']),
                    'opening_date': timezone.now().date(),
                    'deadline': timezone.now().date() + timedelta(days=30),
                    'status': 'Published',
                    'logo': demo_logo,
                },
            )
        self.stdout.write('Companies and opportunities ensured.')

    def create_notices(self):
        for i in range(1, 11):
            Notice.objects.get_or_create(
                title=f'Notice {i}',
                defaults={
                    'description': f'Detailed description for notice {i}.',
                    'category': random.choice(['Academic', 'Event', 'Placement', 'General']),
                    'department': Department.objects.order_by('?').first(),
                    'priority': random.choice(['Low', 'Normal', 'High', 'Urgent']),
                    'publication_date': timezone.now().date() - timedelta(days=i),
                    'expiry_date': timezone.now().date() + timedelta(days=30),
                    'is_published': True,
                },
            )
        self.stdout.write('Notices created/ensured.')

    def create_academic_calendar_events(self):
        event_types = ['Semester Start', 'Holiday', 'Examination', 'Academic Activity']
        for i in range(1, 6):
            start = timezone.now().date() + timedelta(days=i*10)
            AcademicCalendarEvent.objects.get_or_create(
                title=f'Calendar Event {i}',
                defaults={
                    'description': f'Description for calendar event {i}.',
                    'event_type': random.choice(event_types),
                    'start_date': start,
                    'end_date': start + timedelta(days=1),
                    'department': Department.objects.order_by('?').first(),
                    'program': Program.objects.order_by('?').first(),
                    'is_published': True,
                },
            )
        self.stdout.write('Academic calendar events ensured.')

    def create_contact_messages(self):
        for i in range(1, 6):
            ContactMessage.objects.get_or_create(
                email=f'user{i}@example.com',
                defaults={
                    'name': f'User {i}',
                    'subject': f'Inquiry {i}',
                    'message': f'This is a sample inquiry message number {i}.',
                },
            )
        self.stdout.write('Contact messages created/ensured.')
