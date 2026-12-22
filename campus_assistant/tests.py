import datetime
import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from academics.models import Examination, Program, Scholarship, Subject
from accounts.models import FacultyProfile
from core.models import AcademicCalendarEvent, Document, Notice
from departments.models import Department
from events.models import Event
from placements.models import Company, Opportunity

from .models import CampusFAQ, UnansweredQuery
from .services import detect_topic

User = get_user_model()


class CampusAssistantTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='student1',
            password='password123',
            first_name='Aarav',
            last_name='Sharma',
        )
        self.faculty_user = User.objects.create_user(
            username='prof1',
            password='password123',
            first_name='Meera',
            last_name='Verma',
        )

        self.dept = Department.objects.create(
            name='Computer Science',
            code='CSE',
            description='Computer Science Department',
            head_of_department='Dr. Meera Verma',
            location='Block A',
        )
        self.other_dept = Department.objects.create(
            name='Mechanical Engineering',
            code='ME',
            description='Mechanical Department',
        )

        self.btech = Program.objects.create(
            name='B.Tech Computer Science',
            code='BTECH-CSE',
            department=self.dept,
            degree_type='UG',
            duration='4 Years',
            description='Undergraduate CS program',
            eligibility='10+2 with PCM',
            fees=Decimal('120000.00'),
            intake=120,
        )
        self.mba = Program.objects.create(
            name='Master of Business Administration',
            code='MBA',
            department=self.other_dept,
            degree_type='PG',
            duration='2 Years',
            description='Postgraduate business program',
            eligibility='Graduation with 50%',
            fees=Decimal('95000.00'),
            intake=60,
        )

        self.faculty = FacultyProfile.objects.create(
            user=self.faculty_user,
            employee_id='EMP001',
            department=self.dept,
            designation='Professor',
            specialization='Algorithms',
        )

        self.chat_url = reverse('campus_assistant:chat')
        self.api_url = reverse('campus_assistant:chat_api')

    def _post_json(self, payload):
        return self.client.post(
            self.api_url,
            data=json.dumps(payload),
            content_type='application/json',
        )

    def test_auth_and_method_restrictions(self):
        self.assertEqual(self.client.get(self.chat_url).status_code, 302)
        self.assertEqual(self._post_json({'question': 'Admissions'}).status_code, 302)

        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.chat_url).status_code, 200)
        self.assertEqual(self.client.get(self.api_url).status_code, 405)

    def test_api_validation_errors(self):
        self.client.force_login(self.user)

        self.assertEqual(self._post_json({'question': '   '}).status_code, 400)
        self.assertEqual(self._post_json({'question': 'a' * 501}).status_code, 400)
        self.assertEqual(self._post_json({'question': 123}).status_code, 400)

        resp_invalid_json = self.client.post(
            self.api_url,
            data='{not-json',
            content_type='application/json',
        )
        self.assertEqual(resp_invalid_json.status_code, 400)

        resp_list = self.client.post(
            self.api_url,
            data='["hello"]',
            content_type='application/json',
        )
        self.assertEqual(resp_list.status_code, 400)

        resp_form = self.client.post(self.api_url, {'question': 'hello'})
        self.assertEqual(resp_form.status_code, 200)
        self.assertEqual(resp_form.json()['topic'], 'greetings')

    def test_word_boundary_and_weighted_intent_detection(self):
        self.assertEqual(detect_topic('I want coffee'), 'other')
        self.assertEqual(detect_topic('How to apply for scholarship?'), 'scholarships')
        self.assertEqual(detect_topic('BTECH-CSE fees kitni hai?'), 'fees')
        self.assertEqual(detect_topic('hi there'), 'greetings')
        self.assertEqual(detect_topic('What is my attendance?'), 'other')
        self.assertEqual(detect_topic('Show my exam results'), 'other')
        # Typo tolerance
        self.assertEqual(detect_topic('scholership details'), 'scholarships')
        self.assertEqual(detect_topic('admsion process'), 'admissions')
        self.assertEqual(detect_topic('libary timing'), 'library')

    def test_faq_document_search_and_unanswered_logging(self):
        CampusFAQ.objects.create(
            title='Campus Bus Timing',
            keywords='bus route, transport timing, shuttle',
            answer='University buses run from 7:30 AM to 6:30 PM on weekdays.',
            is_active=True,
            priority=20,
        )
        Document.objects.create(
            title='CSE Syllabus 2026',
            category='Syllabus',
            file=SimpleUploadedFile('cse_syllabus.pdf', b'%PDF-1.4 test'),
            is_published=True,
        )

        self.client.force_login(self.user)

        faq_resp = self._post_json({'question': 'Tell me the bus route'})
        self.assertEqual(faq_resp.status_code, 200)
        self.assertEqual(faq_resp.json()['topic'], 'faq')
        self.assertIn('7:30 AM', faq_resp.json()['answer'])

        doc_resp = self._post_json({'question': 'Download syllabus pdf'})
        self.assertEqual(doc_resp.status_code, 200)
        doc_data = doc_resp.json()
        self.assertEqual(doc_data['topic'], 'documents')
        self.assertIn('CSE Syllabus 2026', doc_data['answer'])
        self.assertTrue(len(doc_data['links']) >= 1)
        self.assertTrue(len(doc_data['suggestions']) >= 1)

        self._post_json({'question': 'Random unknown campus query'})
        self._post_json({'question': 'Random unknown campus query'})
        logged = UnansweredQuery.objects.get(question='Random unknown campus query')
        self.assertEqual(logged.hit_count, 2)

    def test_program_fee_and_department_filtering(self):
        self.client.force_login(self.user)
        resp = self._post_json({'question': 'What is the fee for BTECH-CSE?'})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['topic'], 'fees')
        self.assertIn('B.Tech Computer Science', data['answer'])
        self.assertIn('120,000.00', data['answer'])
        self.assertNotIn('Master of Business Administration', data['answer'])

        fac_resp = self._post_json({'question': 'CSE faculty'})
        self.assertEqual(fac_resp.status_code, 200)
        self.assertEqual(fac_resp.json()['topic'], 'faculty')
        self.assertIn('Meera Verma', fac_resp.json()['answer'])

    def test_events_only_returns_published_upcoming(self):
        now = timezone.now()
        Event.objects.create(
            title='Published Tech Talk',
            description='AI session',
            category='Seminar',
            venue='Auditorium',
            start_datetime=now + datetime.timedelta(days=2),
            end_datetime=now + datetime.timedelta(days=2, hours=2),
            status='Published',
        )
        Event.objects.create(
            title='Secret Draft Event',
            description='Internal draft',
            category='Seminar',
            venue='Room 1',
            start_datetime=now + datetime.timedelta(days=3),
            end_datetime=now + datetime.timedelta(days=3, hours=1),
            status='Draft',
        )
        Event.objects.create(
            title='Cancelled Fest',
            description='Cancelled',
            category='Cultural',
            venue='Ground',
            start_datetime=now + datetime.timedelta(days=4),
            end_datetime=now + datetime.timedelta(days=4, hours=3),
            status='Cancelled',
        )

        self.client.force_login(self.user)
        resp = self._post_json({'question': 'Upcoming events'})
        self.assertEqual(resp.status_code, 200)
        answer = resp.json()['answer']
        self.assertIn('Published Tech Talk', answer)
        self.assertNotIn('Secret Draft Event', answer)
        self.assertNotIn('Cancelled Fest', answer)

    def test_notices_excludes_expired(self):
        today = timezone.localdate()
        Notice.objects.create(
            title='Active Exam Notice',
            description='Exam forms are open.',
            category='Examination',
            publication_date=today,
            expiry_date=today + datetime.timedelta(days=5),
            is_published=True,
        )
        Notice.objects.create(
            title='Expired Old Notice',
            description='Old circular.',
            category='General',
            publication_date=today - datetime.timedelta(days=10),
            expiry_date=today - datetime.timedelta(days=1),
            is_published=True,
        )

        self.client.force_login(self.user)
        resp = self._post_json({'question': 'Latest university news and notices'})
        self.assertEqual(resp.status_code, 200)
        answer = resp.json()['answer']
        self.assertIn('Active Exam Notice', answer)
        self.assertNotIn('Expired Old Notice', answer)

    def test_personal_queries_redirect_to_portal(self):
        self.client.force_login(self.user)
        for query in ('What is my attendance?', 'Show my exam results'):
            resp = self._post_json({'question': query})
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data['topic'], 'other')
            self.assertIn('My Portal', data['answer'])

    def test_scholarships_calendar_and_placements(self):
        today = timezone.localdate()
        Scholarship.objects.create(
            name='Merit Excellence Scholarship',
            eligibility_criteria='85% and above',
            amount=Decimal('25000.00'),
            opening_date=today - datetime.timedelta(days=5),
            closing_date=today + datetime.timedelta(days=20),
            is_active=True,
        )
        AcademicCalendarEvent.objects.create(
            title='Winter Break',
            event_type='Holiday',
            start_date=today + datetime.timedelta(days=10),
            end_date=today + datetime.timedelta(days=15),
            is_published=True,
        )
        comp = Company.objects.create(name='TechCorp')
        Opportunity.objects.create(
            title='Backend Intern',
            company=comp,
            opportunity_type='Internship',
            description='Django internship',
            required_skills='Python, Django',
            eligibility_criteria='B.Tech CSE',
            department=self.dept,
            work_location='Bengaluru',
            work_mode='Hybrid',
            deadline=today + datetime.timedelta(days=15),
            salary='25,000/month',
            status='Published',
        )

        self.client.force_login(self.user)
        self.assertIn('Merit Excellence Scholarship', self._post_json({'question': 'Scholarships'}).json()['answer'])
        self.assertIn('Winter Break', self._post_json({'question': 'Academic Calendar'}).json()['answer'])
        self.assertIn('Backend Intern', self._post_json({'question': 'Career & Placements'}).json()['answer'])

    def test_course_department_fee_location_and_hinglish_queries(self):
        science_dept = Department.objects.create(
            name='School of Science',
            code='SOS',
            description='Science Department',
            head_of_department='Dr. Sunita Verma',
            location='Discovery Labs, 1st Floor',
        )
        bsc_phy = Program.objects.create(
            name='Bachelor of Science (Physics)',
            code='BSC-PHY',
            department=science_dept,
            degree_type='UG',
            duration='3 Years',
            description='Physics undergraduate program',
            eligibility='10+2 with Physics',
            fees=Decimal('40000.00'),
            intake=60,
        )
        Subject.objects.create(
            name='Data Structures & Algorithms',
            code='CS201',
            program=self.btech,
            semester=2,
            credits=4,
        )

        self.client.force_login(self.user)

        # Department disambiguation: Computer Science must not also match School of Science
        cs_resp = self._post_json({'question': 'Computer Science department courses and fees'})
        self.assertEqual(cs_resp.status_code, 200)
        cs_data = cs_resp.json()
        self.assertEqual(cs_data['topic'], 'departments')
        self.assertIn('B.Tech Computer Science', cs_data['answer'])
        self.assertIn('120,000.00', cs_data['answer'])
        self.assertIn('Block A', cs_data['answer'])
        self.assertIn('Dr. Meera Verma', cs_data['answer'])
        self.assertNotIn('School of Science', cs_data['answer'])

        # Department-level fee query filters to that department
        dept_fee = self._post_json({'question': 'Computer Science department fees'}).json()
        self.assertEqual(dept_fee['topic'], 'fees')
        self.assertIn('B.Tech Computer Science', dept_fee['answer'])
        self.assertNotIn('Bachelor of Science (Physics)', dept_fee['answer'])

        # Dotted degree + hyphenated code matching
        phy_resp = self._post_json({'question': 'B.Sc Physics fee and location'}).json()
        self.assertEqual(phy_resp['topic'], 'fees')
        self.assertIn(bsc_phy.name, phy_resp['answer'])
        self.assertIn('40,000.00', phy_resp['answer'])
        self.assertIn('Discovery Labs, 1st Floor', phy_resp['answer'])
        self.assertNotIn('Master of Business Administration', phy_resp['answer'])

        # Location + HOD query must route to departments and include location + HOD
        hod_loc = self._post_json({'question': 'Computer Science location and HOD'}).json()
        self.assertEqual(hod_loc['topic'], 'departments')
        self.assertIn('Block A', hod_loc['answer'])
        self.assertIn('Dr. Meera Verma', hod_loc['answer'])

        # Location-based search finds matching department
        loc_search = self._post_json({'question': 'Discovery Labs mein kaunse courses hain'}).json()
        self.assertEqual(loc_search['topic'], 'departments')
        self.assertIn('School of Science', loc_search['answer'])
        self.assertIn('Bachelor of Science (Physics)', loc_search['answer'])

        # Subjects query includes program subjects
        subj_resp = self._post_json({'question': 'BTECH-CSE subjects'}).json()
        self.assertEqual(subj_resp['topic'], 'departments')
        self.assertIn('Data Structures & Algorithms', subj_resp['answer'])
        self.assertIn('CS201', subj_resp['answer'])

        # Hinglish overview queries return complete course, department, fee, and location info
        for q, expected_topic in (
            ('kismai konsa course chlra', 'departments'),
            ('konse dept mai chlra hai', 'departments'),
            ('konsa dept mai kaha run kra hai', 'departments'),
            ('konsi fee konse course ki', 'fees'),
        ):
            r = self._post_json({'question': q}).json()
            self.assertEqual(r['topic'], expected_topic)
            self.assertIn('B.Tech Computer Science', r['answer'])
            self.assertIn('120,000.00', r['answer'])
            self.assertIn('Block A', r['answer'])

        # Soft location words should not override facilities or library
        self.assertEqual(detect_topic('Where is hostel?'), 'facilities')
        self.assertEqual(detect_topic('Where is the library?'), 'library')

    def test_university_qa_subintents_comparisons_and_session_followup(self):
        self.dept.email = 'cse@campushub-portal.edu'
        self.dept.phone = '+91 90000 11111'
        self.dept.save()

        today = timezone.localdate()
        Examination.objects.create(
            name='BTech Sem 2 Mid Term',
            examination_type='Mid Semester',
            semester=2,
            program=self.btech,
            start_date=today + datetime.timedelta(days=15),
            end_date=today + datetime.timedelta(days=20),
            status='Upcoming',
        )

        self.client.force_login(self.user)

        # Targeted sub-intents
        seats = self._post_json({'question': 'How many seats are in MBA?'}).json()
        self.assertEqual(seats['topic'], 'departments')
        self.assertIn('60 seats', seats['answer'])

        duration = self._post_json({'question': 'What is the duration of BTECH-CSE?'}).json()
        self.assertEqual(duration['topic'], 'departments')
        self.assertIn('4 Years', duration['answer'])

        # Fee budget & lowest fee
        lowest = self._post_json({'question': 'Which course has the lowest fee?'}).json()
        self.assertEqual(lowest['topic'], 'fees')
        self.assertIn('Master of Business Administration', lowest['answer'])

        budget = self._post_json({'question': 'Courses under 100000'}).json()
        self.assertEqual(budget['topic'], 'fees')
        self.assertIn('Master of Business Administration', budget['answer'])
        self.assertNotIn('B.Tech Computer Science', budget['answer'])

        # Comparison query
        cmp_resp = self._post_json({'question': 'BTECH-CSE vs MBA'}).json()
        self.assertEqual(cmp_resp['topic'], 'departments')
        self.assertIn('Program Comparison', cmp_resp['answer'])
        self.assertIn('B.Tech Computer Science', cmp_resp['answer'])
        self.assertIn('Master of Business Administration', cmp_resp['answer'])

        # Department contact query
        contact_resp = self._post_json({'question': 'Computer Science email and phone number'}).json()
        self.assertEqual(contact_resp['topic'], 'contact')
        self.assertIn('cse@campushub-portal.edu', contact_resp['answer'])
        self.assertIn('+91 90000 11111', contact_resp['answer'])

        # Upcoming exams & about university
        exam_resp = self._post_json({'question': 'Upcoming exams for BTECH-CSE'}).json()
        self.assertEqual(exam_resp['topic'], 'exams')
        self.assertIn('BTech Sem 2 Mid Term', exam_resp['answer'])

        about_resp = self._post_json({'question': 'Tell me about CampusHub university'}).json()
        self.assertEqual(about_resp['topic'], 'about')
        self.assertIn('Departments', about_resp['answer'])

        # Multi-turn follow-up via session context
        turn1 = self._post_json({'question': 'Tell me about BTECH-CSE'}).json()
        self.assertEqual(turn1['topic'], 'departments')
        self.assertIn('B.Tech Computer Science', turn1['answer'])

        turn2 = self._post_json({'question': 'What is its fee?'}).json()
        self.assertEqual(turn2['topic'], 'fees')
        self.assertIn('120,000.00', turn2['answer'])
        self.assertNotIn('Master of Business Administration', turn2['answer'])

        turn3 = self._post_json({'question': 'Where is it located?'}).json()
        self.assertEqual(turn3['topic'], 'departments')
        self.assertIn('Block A', turn3['answer'])
