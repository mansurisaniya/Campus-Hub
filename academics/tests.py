import datetime
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from departments.models import Department
from accounts.models import FacultyProfile, StudentProfile
from .models import (
    Program, Subject, StudentSubjectEnrollment, Attendance,
    Assignment, AssignmentSubmission, StudyMaterial, Timetable,
    Examination, ExamSchedule, Marks
)



class Phase3AcademicManagementTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Department & Program
        self.dept = Department.objects.create(name='School of Computer Science', code='SCS', description='CS Dept')
        self.prog = Program.objects.create(name='BCA', code='BCA', department=self.dept, degree_type='UG')
        self.subject1 = Subject.objects.create(name='Data Structures', code='BCA201', program=self.prog, semester=2, credits=4)
        self.subject2 = Subject.objects.create(name='DBMS', code='BCA202', program=self.prog, semester=2, credits=4)

        # Faculty User
        self.fac_user = User.objects.create_user(username='prof_test', email='prof_test@example.com', password='Password123!')
        self.fac_user.profile.role = 'faculty'
        self.fac_user.profile.save()
        self.fac_prof = FacultyProfile.objects.create(
            user=self.fac_user, employee_id='FAC-TEST-01', department=self.dept, designation='Professor'
        )
        self.fac_prof.subjects.add(self.subject1, self.subject2)

        # Student User
        self.stu_user = User.objects.create_user(username='stu_test', email='stu_test@example.com', password='Password123!')
        self.stu_user.profile.role = 'student'
        self.stu_user.profile.save()
        self.stu_prof = StudentProfile.objects.create(
            user=self.stu_user, student_id='STU-TEST-01', department=self.dept, program=self.prog, semester=2
        )

        # Enroll student
        StudentSubjectEnrollment.objects.create(student=self.stu_prof, subject=self.subject1, semester=2, status='Active')
        StudentSubjectEnrollment.objects.create(student=self.stu_prof, subject=self.subject2, semester=2, status='Active')

    def test_faculty_attendance_marking_and_duplicate_prevention(self):
        self.client.login(username='prof_test', password='Password123!')
        today_str = datetime.date.today().strftime('%Y-%m-%d')

        post_data = {
            f'status_{self.stu_prof.pk}': 'Present',
            f'remarks_{self.stu_prof.pk}': 'On time'
        }
        res = self.client.post(
            f"{reverse('academics:mark_attendance')}?subject={self.subject1.pk}&date={today_str}",
            data=post_data,
            follow=True
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Attendance.objects.count(), 1)
        rec = Attendance.objects.first()
        self.assertEqual(rec.status, 'Present')

        # Re-posting updates existing record rather than creating duplicate
        post_data_update = {
            f'status_{self.stu_prof.pk}': 'Late',
            f'remarks_{self.stu_prof.pk}': '10 mins late'
        }
        res2 = self.client.post(
            f"{reverse('academics:mark_attendance')}?subject={self.subject1.pk}&date={today_str}",
            data=post_data_update,
            follow=True
        )
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(Attendance.objects.count(), 1)
        rec_updated = Attendance.objects.first()
        self.assertEqual(rec_updated.status, 'Late')

    def test_student_attendance_summary_view(self):
        Attendance.objects.create(student=self.stu_prof, subject=self.subject1, faculty=self.fac_prof, date=datetime.date.today(), status='Present')
        
        self.client.login(username='stu_test', password='Password123!')
        res = self.client.get(reverse('academics:student_attendance'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, '100.0%')
        self.assertContains(res, 'Data Structures')

    def test_assignment_creation_and_evaluation_flow(self):
        # 1. Faculty creates assignment
        self.client.login(username='prof_test', password='Password123!')
        deadline_str = (timezone.now() + datetime.timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')
        
        asgn_data = {
            'subject': self.subject1.pk,
            'title': 'Test Assignment 1',
            'description': 'Solve questions 1-5',
            'deadline': deadline_str,
            'max_marks': 50,
            'status': 'Active'
        }
        res_create = self.client.post(reverse('academics:create_assignment'), data=asgn_data, follow=True)
        self.assertEqual(res_create.status_code, 200)
        self.assertEqual(Assignment.objects.count(), 1)
        asgn = Assignment.objects.first()

        self.client.logout()

        # 2. Student views assignment list
        self.client.login(username='stu_test', password='Password123!')
        res_stu_list = self.client.get(reverse('academics:student_assignment_list'))
        self.assertEqual(res_stu_list.status_code, 200)
        self.assertContains(res_stu_list, 'Test Assignment 1')

    def test_timetable_schedule_views(self):
        Timetable.objects.create(
            program=self.prog,
            semester=2,
            subject=self.subject1,
            faculty=self.fac_prof,
            day='Monday',
            start_time=datetime.time(9, 0),
            end_time=datetime.time(10, 0),
            room='Lab 201'
        )

        # Student timetable view
        self.client.login(username='stu_test', password='Password123!')
        res_stu_tt = self.client.get(reverse('academics:student_timetable'))
        self.assertEqual(res_stu_tt.status_code, 200)
        self.assertContains(res_stu_tt, 'Lab 201')
        self.assertContains(res_stu_tt, 'BCA201')

        self.client.logout()

        # Faculty timetable view
        self.client.login(username='prof_test', password='Password123!')
        res_fac_tt = self.client.get(reverse('academics:faculty_timetable'))
        self.assertEqual(res_fac_tt.status_code, 200)
        self.assertContains(res_fac_tt, 'Lab 201')


class Phase4ExaminationAndResultTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.dept = Department.objects.create(name='Engineering', code='ENG', description='Eng Dept')
        self.prog = Program.objects.create(name='BTech CSE', code='BTECH-CSE', department=self.dept, degree_type='UG')

        self.sub1 = Subject.objects.create(name='Mathematics I', code='MATH101', program=self.prog, semester=1, credits=4)
        self.sub2 = Subject.objects.create(name='Physics I', code='PHY101', program=self.prog, semester=1, credits=3)

        # Admin user
        self.admin_user = User.objects.create_superuser(username='admin_test', email='admin@example.com', password='Password123!')
        self.admin_user.profile.role = 'admin'
        self.admin_user.profile.save()

        # Faculty user
        self.fac_user = User.objects.create_user(username='fac_eval', email='fac_eval@example.com', password='Password123!')
        self.fac_user.profile.role = 'faculty'
        self.fac_user.profile.save()
        self.fac_prof = FacultyProfile.objects.create(user=self.fac_user, employee_id='FAC-EVAL-01', department=self.dept)
        self.fac_prof.subjects.add(self.sub1) # Only assigned to sub1

        # Student user
        self.stu_user = User.objects.create_user(username='stu_eval', email='stu_eval@example.com', password='Password123!')
        self.stu_user.profile.role = 'student'
        self.stu_user.profile.save()
        self.stu_prof = StudentProfile.objects.create(user=self.stu_user, student_id='STU-EVAL-01', department=self.dept, program=self.prog, semester=1)

        StudentSubjectEnrollment.objects.create(student=self.stu_prof, subject=self.sub1, semester=1, status='Active')
        StudentSubjectEnrollment.objects.create(student=self.stu_prof, subject=self.sub2, semester=1, status='Active')

        # Examination
        self.exam = Examination.objects.create(
            name='End Sem 2024', examination_type='End Semester', academic_year='2024-2025',
            program=self.prog, semester=1, start_date=datetime.date.today(), end_date=datetime.date.today(), status='Completed'
        )

    def test_marks_auto_grade_calculation(self):
        m = Marks.objects.create(
            student=self.stu_prof, examination=self.exam, subject=self.sub1,
            internal_marks=Decimal('28.0'), external_marks=Decimal('67.0'), practical_marks=Decimal('0.0'), maximum_marks=Decimal('100.0')
        )
        self.assertEqual(m.total_marks, Decimal('95.0'))
        self.assertEqual(m.grade, 'A+')
        self.assertEqual(m.grade_point, Decimal('10.00'))

    def test_faculty_cannot_edit_unassigned_subject_marks(self):
        self.client.login(username='fac_eval', password='Password123!')
        # Try to enter marks for sub2 (unassigned to fac_prof)
        res = self.client.get(reverse('academics:faculty_marks_entry', kwargs={'examination_id': self.exam.id, 'subject_id': self.sub2.id}))
        self.assertEqual(res.status_code, 403)

    def test_student_cannot_view_draft_or_unapproved_marks(self):
        # Create draft marks
        m = Marks.objects.create(
            student=self.stu_prof, examination=self.exam, subject=self.sub1,
            internal_marks=Decimal('20.0'), external_marks=Decimal('50.0'), maximum_marks=Decimal('100.0'), status='Draft'
        )

        self.client.login(username='stu_eval', password='Password123!')
        res = self.client.get(reverse('academics:student_results'))
        self.assertEqual(res.status_code, 200)
        # Draft marks should not be visible to student
        self.assertNotContains(res, '70.00')

        # Now approve & publish marks
        m.status = 'Published'
        m.save()

        res_pub = self.client.get(reverse('academics:student_results'))
        self.assertEqual(res_pub.status_code, 200)
        self.assertContains(res_pub, '70.00')
        self.assertContains(res_pub, 'B+')

    def test_admin_result_approval_workflow(self):
        m = Marks.objects.create(
            student=self.stu_prof, examination=self.exam, subject=self.sub1,
            internal_marks=Decimal('25.0'), external_marks=Decimal('55.0'), maximum_marks=Decimal('100.0'), status='Under Review'
        )

        self.client.login(username='admin_test', password='Password123!')
        res_approval = self.client.post(
            reverse('academics:admin_result_approval'),
            data={'action': 'publish', 'selected_marks': [m.id]},
            follow=True
        )
        self.assertEqual(res_approval.status_code, 200)
        m.refresh_from_db()
        self.assertEqual(m.status, 'Published')

