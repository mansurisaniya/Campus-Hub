from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from accounts.models import UserProfile, FacultyProfile, StudentProfile
from departments.models import Department
from academics.models import Program


class Phase2AuthAndDirectoryTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name='School of Computer Science', code='SCS', description='CS')
        self.prog = Program.objects.create(name='BCA', code='BCA', department=self.dept, degree_type='UG')

        # Faculty User
        self.fac_user = User.objects.create_user(username='prof1', email='prof1@example.com', password='Password123!')
        self.fac_user.profile.role = 'faculty'
        self.fac_user.profile.save()
        self.fac_prof = FacultyProfile.objects.create(
            user=self.fac_user,
            employee_id='FAC-101',
            department=self.dept,
            designation='Professor'
        )

        # Student User
        self.stu_user = User.objects.create_user(username='stu1', email='stu1@example.com', password='Password123!')
        self.stu_user.profile.role = 'student'
        self.stu_user.profile.save()
        self.stu_prof = StudentProfile.objects.create(
            user=self.stu_user,
            student_id='STU-101',
            department=self.dept,
            program=self.prog,
            semester=1
        )

    def test_public_faculty_directory_page(self):
        response = self.client.get(reverse('accounts:faculty_directory'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'prof1')
        self.assertContains(response, 'Professor')

    def test_student_directory_access_control(self):
        # Anonymous user -> Redirects to login
        res_anon = self.client.get(reverse('accounts:student_directory'))
        self.assertRedirects(res_anon, reverse('accounts:login'))

        # Logged in as Student -> Blocked with 403 Access Denied
        self.client.login(username='stu1', password='Password123!')
        res_stu = self.client.get(reverse('accounts:student_directory'))
        self.assertEqual(res_stu.status_code, 403)
        self.assertContains(res_stu, 'Access Denied', status_code=403)

        self.client.logout()

        # Logged in as Faculty -> 200 OK
        self.client.login(username='prof1', password='Password123!')
        res_fac = self.client.get(reverse('accounts:student_directory'))
        self.assertEqual(res_fac.status_code, 200)
        self.assertContains(res_fac, 'STU-101')
        self.assertContains(res_fac, 'stu1')
