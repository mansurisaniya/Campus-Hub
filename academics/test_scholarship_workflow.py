import datetime
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from accounts.models import StudentProfile
from .models import Scholarship, ScholarshipApplication

class ScholarshipWorkflowTests(TestCase):
    def setUp(self):
        # Create admin user
        self.admin_user = User.objects.create_superuser(username='admin', email='admin@example.com', password='AdminPass123!')
        self.admin_user.profile.role = 'admin'
        self.admin_user.profile.save()
        # Create student user
        self.student_user = User.objects.create_user(username='student', email='student@example.com', password='StudentPass123!')
        self.student_user.profile.role = 'student'
        self.student_user.profile.save()
        self.student_profile = StudentProfile.objects.create(user=self.student_user, student_id='STU-001')
        # Create a scholarship
        self.scholarship = Scholarship.objects.create(
            name='Test Scholarship',
            description='Test description',
            amount=Decimal('1000.00'),
            opening_date=timezone.now().date() - datetime.timedelta(days=1),
            closing_date=timezone.now().date() + datetime.timedelta(days=5),
            required_documents='Transcript',
            is_active=True
        )
        self.client = Client()

    def test_scholarship_listing_visible_to_student(self):
        self.client.login(username='student', password='StudentPass123!')
        response = self.client.get(reverse('academics:scholarship_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.scholarship.name)

    def test_scholarship_detail_shows_notice(self):
        self.client.login(username='student', password='StudentPass123!')
        response = self.client.get(reverse('academics:scholarship_detail', args=[self.scholarship.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Required documents must be submitted offline")

    def test_student_can_apply_before_deadline(self):
        self.client.login(username='student', password='StudentPass123!')
        url = reverse('academics:scholarship_detail', args=[self.scholarship.pk])
        response = self.client.post(url, follow=True)
        self.assertRedirects(response, url)
        self.assertTrue(ScholarshipApplication.objects.filter(scholarship=self.scholarship, student=self.student_profile).exists())
        app = ScholarshipApplication.objects.get(scholarship=self.scholarship, student=self.student_profile)
        self.assertEqual(app.status, 'Pending')

    def test_prevent_duplicate_application(self):
        # First application
        ScholarshipApplication.objects.create(scholarship=self.scholarship, student=self.student_profile)
        self.client.login(username='student', password='StudentPass123!')
        url = reverse('academics:scholarship_detail', args=[self.scholarship.pk])
        response = self.client.post(url, follow=True)
        # Should not create second; stays on same page with message
        self.assertEqual(ScholarshipApplication.objects.filter(scholarship=self.scholarship, student=self.student_profile).count(), 1)
        self.assertContains(response, "already applied")

    def test_application_rejected_for_inactive_or_past_deadline(self):
        # Deactivate scholarship
        self.scholarship.is_active = False
        self.scholarship.save()
        self.client.login(username='student', password='StudentPass123!')
        url = reverse('academics:scholarship_detail', args=[self.scholarship.pk])
        response = self.client.post(url, follow=True)
        self.assertContains(response, "cannot apply")
        # Reactivate but set past deadline
        self.scholarship.is_active = True
        self.scholarship.closing_date = timezone.now().date() - datetime.timedelta(days=1)
        self.scholarship.save()
        response = self.client.post(url, follow=True)
        self.assertContains(response, "cannot apply")

    def test_my_applications_page_shows_student_applications(self):
        ScholarshipApplication.objects.create(scholarship=self.scholarship, student=self.student_profile, status='Pending')
        self.client.login(username='student', password='StudentPass123!')
        url = reverse('academics:my_scholarship_applications')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.scholarship.name)
        self.assertContains(response, 'Pending')

    def test_admin_can_view_and_update_status(self):
        app = ScholarshipApplication.objects.create(scholarship=self.scholarship, student=self.student_profile, status='Pending')
        self.client.login(username='admin', password='AdminPass123!')
        url = reverse('academics:admin_scholarship_applications')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.scholarship.name)
        # Update status via POST
        post_data = {'application_id': app.id, 'status': 'Approved'}
        response = self.client.post(url, data=post_data, follow=True)
        self.assertRedirects(response, url)
        app.refresh_from_db()
        self.assertEqual(app.status, 'Approved')

    def test_student_cannot_access_admin_page(self):
        self.client.login(username='student', password='StudentPass123!')
        url = reverse('academics:admin_scholarship_applications')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_student_cannot_modify_other_students_application(self):
        other_user = User.objects.create_user(username='other', email='other@example.com', password='OtherPass123!')
        other_user.profile.role = 'student'
        other_user.profile.save()
        other_profile = StudentProfile.objects.create(user=other_user, student_id='STU-002')
        app = ScholarshipApplication.objects.create(scholarship=self.scholarship, student=other_profile, status='Pending')
        self.client.login(username='student', password='StudentPass123!')
        url = reverse('academics:admin_scholarship_applications')
        post_data = {'application_id': app.id, 'status': 'Approved'}
        response = self.client.post(url, data=post_data)
        self.assertEqual(response.status_code, 403)

    def test_invalid_requests_handled_safely(self):
        self.client.login(username='student', password='StudentPass123!')
        # Non‑existent scholarship
        response = self.client.get(reverse('academics:scholarship_detail', args=[9999]))
        self.assertEqual(response.status_code, 404)
        # Missing POST data
        url = reverse('academics:scholarship_detail', args=[self.scholarship.pk])
        response = self.client.post(url, {}, follow=True)
        self.assertContains(response, "Your application has been recorded")
