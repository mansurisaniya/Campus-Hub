import datetime
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from accounts.models import StudentProfile
from departments.models import Department
from .models import ComplaintCategory, IssueType, Complaint

User = get_user_model()

class ComplaintSubmissionTests(TestCase):
    def setUp(self):
        # Create a user and associated student profile
        self.user = User.objects.create_user(username='student1', password='testpass123')
        self.student_profile = StudentProfile.objects.create(user=self.user, student_id='S12345')
        # Create a department (required for foreign key, optional in form)
        self.dept = Department.objects.create(name='Computer Science', code='CS', description='CS Dept')
        # Ensure active category and issue type exist (or create them)
        self.category, _ = ComplaintCategory.objects.get_or_create(name='Classroom & Infrastructure')
        # Ensure the category is active
        if not self.category.is_active:
            self.category.is_active = True
            self.category.save()
        self.issue_type, _ = IssueType.objects.get_or_create(
            category=self.category,
            name='Air Conditioning Issue',
            defaults={'suggested_priority': 'Medium', 'is_safety_related': False},
        )
        # Ensure the issue type is active
        if not self.issue_type.is_active:
            self.issue_type.is_active = True
            self.issue_type.save()
        self.client = Client()
        self.client.login(username='student1', password='testpass123')
        self.submit_url = reverse('grievances:student_create')

    def test_missing_issue_type_returns_form_error(self):
        # Submit form without issue_type (should be required)
        data = {
            'category': self.category.id,
            # 'issue_type' omitted deliberately
            'department': self.dept.id,
            'location': 'Room 101',
            'subject': 'Test subject',
            'description': 'Valid description with sufficient length.',
            'incident_date': datetime.date.today().isoformat(),
            'is_anonymous_to_assigned_staff': False,
        }
        response = self.client.post(self.submit_url, data)
        # Form should be re-rendered with errors, status code 200
        self.assertEqual(response.status_code, 200)
        form = response.context['form']
        self.assertIn('issue_type', form.errors)
        self.assertEqual(form.errors['issue_type'], ['This field is required.'])

    def test_valid_complaint_submission_creates_record(self):
        data = {
            'category': self.category.id,
            'issue_type': self.issue_type.id,
            'department': self.dept.id,
            'location': 'Room 101',
            'subject': 'Air conditioning not working',
            'description': 'The air conditioning has been malfunctioning for 2 days causing discomfort.',
            'incident_date': datetime.date.today().isoformat(),
            'is_anonymous_to_assigned_staff': False,
        }
        response = self.client.post(self.submit_url, data, follow=True)
        # Should redirect to detail view after successful creation
        self.assertRedirects(response, reverse('grievances:student_detail', kwargs={'complaint_number': Complaint.objects.first().complaint_number}))
        # Verify complaint exists and fields match
        complaint = Complaint.objects.get()
        self.assertEqual(complaint.student, self.student_profile)
        self.assertEqual(complaint.category, self.category)
        self.assertEqual(complaint.issue_type, self.issue_type)
        self.assertEqual(complaint.location, 'Room 101')
        self.assertEqual(complaint.subject, 'Air conditioning not working')
