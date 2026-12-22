import datetime
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from departments.models import Department
from academics.models import (
    Program, Subject, StudentSubjectEnrollment, Attendance,
    Assignment, AssignmentSubmission, StudyMaterial, Timetable
)
from accounts.models import UserProfile, FacultyProfile, StudentProfile


class Command(BaseCommand):
    help = 'Seeds complete database for Phase 1, 2 & 3: Academic Structure, Enrollments, Attendance, Assignments, Materials, & Timetable'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Seeding CampusHub Phase 3 Complete Academic Data..."))

        # Clear existing models in order
        Attendance.objects.all().delete()
        AssignmentSubmission.objects.all().delete()
        Assignment.objects.all().delete()
        StudyMaterial.objects.all().delete()
        Timetable.objects.all().delete()
        StudentSubjectEnrollment.objects.all().delete()
        FacultyProfile.objects.all().delete()
        StudentProfile.objects.all().delete()

        # 1. Seed Departments
        dept_data = [
            {
                'name': 'School of Computer Science',
                'code': 'SCS',
                'description': 'Pioneering technology education, artificial intelligence, software engineering, and data science innovation.',
                'vision': 'To lead globally in computer science research and digital solution development.',
                'mission': 'Empowering students with cutting-edge technical skills, ethical software design, and analytical thinking.',
                'head_of_department': 'Dr. Rajesh Sharma',
                'email': 'cs.hod@campushub-portal.edu',
                'phone': '+91 98765 43210',
                'location': 'Tech Tower, 3rd Floor',
                'established_year': 2004
            },
            {
                'name': 'School of Commerce',
                'code': 'SCOM',
                'description': 'Fostering expertise in financial accounting, auditing, taxation, corporate banking, and international commerce.',
                'vision': 'Building future financial leaders and business strategists for global markets.',
                'mission': 'Providing rigorous academic training in trade, economics, and corporate fiscal management.',
                'head_of_department': 'Prof. Vikram Mehta',
                'email': 'commerce.hod@campushub-portal.edu',
                'phone': '+91 98765 43211',
                'location': 'Finance Block, 2nd Floor',
                'established_year': 2001
            },
            {
                'name': 'School of Management',
                'code': 'SOM',
                'description': 'Developing executive leadership, marketing innovation, human resource management, and corporate strategy.',
                'vision': 'To cultivate transformative business leaders with sustainable and ethical mindsets.',
                'mission': 'Bridging academic management theory with practical industry leadership.',
                'head_of_department': 'Dr. Ananya Deshmukh',
                'email': 'management.hod@campushub-portal.edu',
                'phone': '+91 98765 43212',
                'location': 'Executive Complex, 4th Floor',
                'established_year': 2006
            },
            {
                'name': 'School of Science',
                'code': 'SOS',
                'description': 'Advancing fundamental sciences including Applied Physics, Chemistry, Mathematics, and Life Sciences.',
                'vision': 'Unraveling natural phenomena through scientific discovery and interdisciplinary research.',
                'mission': 'Inculcating scientific curiosity, experimental rigor, and academic inquiry.',
                'head_of_department': 'Dr. Sunita Verma',
                'email': 'science.hod@campushub-portal.edu',
                'phone': '+91 98765 43213',
                'location': 'Discovery Labs, 1st Floor',
                'established_year': 1998
            },
            {
                'name': 'School of Arts',
                'code': 'SOA',
                'description': 'Nurturing creative expression, English literature, history, political philosophy, and humanistic studies.',
                'vision': 'Enriching human culture through artistic expression, critical thought, and social awareness.',
                'mission': 'Inspiring creative excellence and intellectual exploration in liberal arts.',
                'head_of_department': 'Prof. Meera Nair',
                'email': 'arts.hod@campushub-portal.edu',
                'phone': '+91 98765 43214',
                'location': 'Humanities Quadrangle, 2nd Floor',
                'established_year': 1995
            }
        ]

        departments_dict = {}
        for d in dept_data:
            dept, created = Department.objects.update_or_create(code=d['code'], defaults=d)
            departments_dict[dept.code] = dept

        # 2. Seed Programs
        prog_data = [
            {'name': 'Bachelor of Computer Applications', 'code': 'BCA', 'department': departments_dict['SCS'], 'degree_type': 'UG', 'duration': '3 Years', 'description': 'Comprehensive undergraduate program covering software development, web architecture, data structures, and database systems.', 'eligibility': '10+2 with Mathematics', 'fees': 45000.00, 'intake': 120},
            {'name': 'Master of Computer Applications', 'code': 'MCA', 'department': departments_dict['SCS'], 'degree_type': 'PG', 'duration': '2 Years', 'description': 'Advanced postgraduate program specializing in enterprise software architecture, cloud computing, and cybersecurity.', 'eligibility': 'BCA / BSc Computer Science', 'fees': 75000.00, 'intake': 60},
            {'name': 'MSc Computer Science', 'code': 'MSCCS', 'department': departments_dict['SCS'], 'degree_type': 'PG', 'duration': '2 Years', 'description': 'Research-driven degree focused on algorithm design, parallel processing, and formal software verification.', 'eligibility': 'BSc Computer Science or equivalent', 'fees': 65000.00, 'intake': 40},
            {'name': 'MSc Artificial Intelligence', 'code': 'MSCAI', 'department': departments_dict['SCS'], 'degree_type': 'PG', 'duration': '2 Years', 'description': 'Specialized program covering deep learning, neural networks, natural language processing, and computer vision.', 'eligibility': 'BSc Computer Science / B.Tech', 'fees': 85000.00, 'intake': 30},
            {'name': 'Bachelor of Commerce', 'code': 'BCOM', 'department': departments_dict['SCOM'], 'degree_type': 'UG', 'duration': '3 Years', 'description': 'Foundational degree in commercial accounting, business law, economics, and corporate taxation.', 'eligibility': '10+2 Commerce / Science', 'fees': 35000.00, 'intake': 150},
            {'name': 'Bachelor of Business Administration', 'code': 'BBA', 'department': departments_dict['SOM'], 'degree_type': 'UG', 'duration': '3 Years', 'description': 'Undergraduate business management program emphasizing marketing, sales, operational management, and entrepreneurship.', 'eligibility': '10+2 in any stream', 'fees': 55000.00, 'intake': 100},
            {'name': 'Master of Business Administration', 'code': 'MBA', 'department': departments_dict['SOM'], 'degree_type': 'PG', 'duration': '2 Years', 'description': 'Premier executive degree specializing in corporate strategy, organizational leadership, and financial management.', 'eligibility': 'Graduation in any discipline', 'fees': 120000.00, 'intake': 90},
        ]

        programs_dict = {}
        for p in prog_data:
            prog, created = Program.objects.get_or_create(code=p['code'], defaults=p)
            programs_dict[prog.code] = prog

        # 3. Seed Subjects
        subj_data = [
            {'name': 'Programming in C & C++', 'code': 'BCA101', 'program': programs_dict['BCA'], 'semester': 1, 'credits': 4},
            {'name': 'Computer Fundamentals & OS', 'code': 'BCA102', 'program': programs_dict['BCA'], 'semester': 1, 'credits': 3},
            {'name': 'Mathematical Foundations', 'code': 'BCA103', 'program': programs_dict['BCA'], 'semester': 1, 'credits': 3},
            {'name': 'Data Structures & Algorithms', 'code': 'BCA201', 'program': programs_dict['BCA'], 'semester': 2, 'credits': 4},
            {'name': 'Database Management Systems', 'code': 'BCA202', 'program': programs_dict['BCA'], 'semester': 2, 'credits': 4},
            {'name': 'Web Technologies (HTML/CSS/JS)', 'code': 'BCA203', 'program': programs_dict['BCA'], 'semester': 2, 'credits': 3},
            {'name': 'Advanced Data Structures', 'code': 'MCA101', 'program': programs_dict['MCA'], 'semester': 1, 'credits': 4},
            {'name': 'Object Oriented Architecture', 'code': 'MCA102', 'program': programs_dict['MCA'], 'semester': 1, 'credits': 4},
            {'name': 'Cloud Computing Systems', 'code': 'MCA201', 'program': programs_dict['MCA'], 'semester': 2, 'credits': 4},
            {'name': 'Financial Accounting', 'code': 'BCOM101', 'program': programs_dict['BCOM'], 'semester': 1, 'credits': 4},
            {'name': 'Principles of Management', 'code': 'BBA101', 'program': programs_dict['BBA'], 'semester': 1, 'credits': 3},
        ]

        subjects_dict = {}
        for s in subj_data:
            subj, created = Subject.objects.get_or_create(code=s['code'], defaults=s)
            subjects_dict[subj.code] = subj

        # 4. Seed Faculty Profiles
        faculty_users_data = [
            {
                'username': 'prof_rajesh',
                'first_name': 'Rajesh',
                'last_name': 'Sharma',
                'email': 'rajesh.sharma@campushub.edu',
                'emp_id': 'FAC-CS-001',
                'dept': departments_dict['SCS'],
                'desig': 'Professor & HOD',
                'qual': 'Ph.D. in Computer Science (IIT Bombay)',
                'spec': 'Artificial Intelligence & Algorithms',
                'exp': 18
            },
            {
                'username': 'prof_priya',
                'first_name': 'Priya',
                'last_name': 'Patel',
                'email': 'priya.patel@campushub.edu',
                'emp_id': 'FAC-CS-002',
                'dept': departments_dict['SCS'],
                'desig': 'Associate Professor',
                'qual': 'M.Tech, Ph.D. in Data Systems',
                'spec': 'Database Systems & Web Architecture',
                'exp': 12
            },
            {
                'username': 'prof_vikram',
                'first_name': 'Vikram',
                'last_name': 'Mehta',
                'email': 'vikram.mehta@campushub.edu',
                'emp_id': 'FAC-CM-001',
                'dept': departments_dict['SCOM'],
                'desig': 'Professor & HOD',
                'qual': 'Ph.D. in Corporate Finance',
                'spec': 'Financial Accounting & Taxation',
                'exp': 20
            },
            {
                'username': 'prof_ananya',
                'first_name': 'Ananya',
                'last_name': 'Deshmukh',
                'email': 'ananya.deshmukh@campushub.edu',
                'emp_id': 'FAC-MG-001',
                'dept': departments_dict['SOM'],
                'desig': 'Professor & HOD',
                'qual': 'MBA (IIM Ahmedabad), Ph.D.',
                'spec': 'Corporate Strategy & Leadership',
                'exp': 16
            },
        ]

        faculty_profiles_dict = {}
        for fu in faculty_users_data:
            user, _ = User.objects.get_or_create(username=fu['username'], defaults={
                'email': fu['email'],
                'first_name': fu['first_name'],
                'last_name': fu['last_name']
            })
            user.set_password('Faculty@12345')
            user.save()
            user.profile.role = 'faculty'
            user.profile.save()

            fac_prof, _ = FacultyProfile.objects.get_or_create(user=user, defaults={
                'employee_id': fu['emp_id'],
                'department': fu['dept'],
                'designation': fu['desig'],
                'qualification': fu['qual'],
                'specialization': fu['spec'],
                'experience': fu['exp'],
                'email': fu['email']
            })
            faculty_profiles_dict[fu['username']] = fac_prof

        # Assign subjects to faculty
        faculty_profiles_dict['prof_rajesh'].subjects.set([subjects_dict['BCA201'], subjects_dict['MCA101'], subjects_dict['BCA101']])
        faculty_profiles_dict['prof_priya'].subjects.set([subjects_dict['BCA202'], subjects_dict['BCA203'], subjects_dict['MCA102']])
        faculty_profiles_dict['prof_vikram'].subjects.set([subjects_dict['BCOM101']])
        faculty_profiles_dict['prof_ananya'].subjects.set([subjects_dict['BBA101']])

        # 5. Seed Students & Subject Enrollments
        student_users_data = [
            {'username': 'stu_aarav', 'first_name': 'Aarav', 'last_name': 'Sharma', 'email': 'aarav.sharma@campushub.edu', 'stu_id': 'STU-2024-001', 'dept': departments_dict['SCS'], 'prog': programs_dict['BCA'], 'sem': 2},
            {'username': 'stu_ananya_g', 'first_name': 'Ananya', 'last_name': 'Gupta', 'email': 'ananya.gupta@campushub.edu', 'stu_id': 'STU-2024-002', 'dept': departments_dict['SCS'], 'prog': programs_dict['MCA'], 'sem': 1},
            {'username': 'stu_rohan', 'first_name': 'Rohan', 'last_name': 'Verma', 'email': 'rohan.verma@campushub.edu', 'stu_id': 'STU-2024-003', 'dept': departments_dict['SCOM'], 'prog': programs_dict['BCOM'], 'sem': 1},
            {'username': 'stu_diya', 'first_name': 'Diya', 'last_name': 'Patel', 'email': 'diya.patel@campushub.edu', 'stu_id': 'STU-2024-004', 'dept': departments_dict['SOM'], 'prog': programs_dict['MBA'], 'sem': 1},
            {'username': 'student1', 'first_name': 'Rahul', 'last_name': 'Kumar', 'email': 'rahul.kumar@campushub.edu', 'stu_id': 'STU-DEMO-01', 'dept': departments_dict['SCS'], 'prog': programs_dict['BCA'], 'sem': 2},
        ]

        student_profiles_dict = {}
        for su in student_users_data:
            user, _ = User.objects.get_or_create(username=su['username'], defaults={
                'email': su['email'],
                'first_name': su['first_name'],
                'last_name': su['last_name']
            })
            user.set_password('Student@12345')
            user.save()
            user.profile.role = 'student'
            user.profile.save()

            stu_prof, _ = StudentProfile.objects.get_or_create(user=user, defaults={
                'student_id': su['stu_id'],
                'department': su['dept'],
                'program': su['prog'],
                'semester': su['sem'],
                'enrollment_status': 'Active'
            })
            student_profiles_dict[su['username']] = stu_prof

            # Enroll student in their program's subjects matching their semester
            prog_subjects = Subject.objects.filter(program=su['prog'], semester=su['sem'])
            for sub in prog_subjects:
                StudentSubjectEnrollment.objects.get_or_create(
                    student=stu_prof, subject=sub, academic_year='2024-2025', semester=su['sem'], defaults={'status': 'Active'}
                )

        # 6. Seed Attendance History
        bca201 = subjects_dict['BCA201']
        bca202 = subjects_dict['BCA202']
        aarav = student_profiles_dict['stu_aarav']
        rahul = student_profiles_dict['student1']
        fac_rajesh = faculty_profiles_dict['prof_rajesh']
        fac_priya = faculty_profiles_dict['prof_priya']

        today = datetime.date.today()
        for i in range(1, 8):
            past_date = today - datetime.timedelta(days=i)
            # Sunday skip
            if past_date.weekday() == 6:
                continue

            status_a = 'Present' if i % 4 != 0 else 'Absent'
            status_r = 'Present' if i % 5 != 0 else 'Late'

            Attendance.objects.get_or_create(student=aarav, subject=bca201, date=past_date, defaults={'faculty': fac_rajesh, 'status': status_a})
            Attendance.objects.get_or_create(student=rahul, subject=bca201, date=past_date, defaults={'faculty': fac_rajesh, 'status': status_r})
            Attendance.objects.get_or_create(student=aarav, subject=bca202, date=past_date, defaults={'faculty': fac_priya, 'status': 'Present'})
            Attendance.objects.get_or_create(student=rahul, subject=bca202, date=past_date, defaults={'faculty': fac_priya, 'status': 'Present'})

        # 7. Seed Assignments & Submissions
        asgn1, _ = Assignment.objects.get_or_create(
            title='Data Structures Lab Assignment 1: Stack & Queue',
            subject=bca201,
            faculty=fac_rajesh,
            defaults={
                'description': 'Implement generic Stack and Queue data structures in C++ with memory management tests.',
                'deadline': timezone.now() + datetime.timedelta(days=5),
                'max_marks': 50,
                'status': 'Active'
            }
        )

        asgn2, _ = Assignment.objects.get_or_create(
            title='DBMS Project Phase 1: E-R Diagram & Schema Normalization',
            subject=bca202,
            faculty=fac_priya,
            defaults={
                'description': 'Design 3NF normalized database schema for Campus Management System.',
                'deadline': timezone.now() + datetime.timedelta(days=7),
                'max_marks': 100,
                'status': 'Active'
            }
        )

        # Seed sample submission for Aarav
        AssignmentSubmission.objects.get_or_create(
            assignment=asgn1,
            student=aarav,
            defaults={
                'remarks': 'Submitted implementation code in zip format.',
                'marks': 48,
                'feedback': 'Excellent memory allocation management and clean code documentation.',
                'status': 'Evaluated'
            }
        )

        # 8. Seed Study Materials
        StudyMaterial.objects.get_or_create(
            title='Unit 1 - Linear & Non-Linear Data Structures Notes',
            subject=bca201,
            faculty=fac_rajesh,
            defaults={
                'description': 'Comprehensive lecture notes covering Arrays, Linked Lists, Stacks, and Queues.',
                'material_type': 'Lecture Notes',
                'is_active': True
            }
        )
        StudyMaterial.objects.get_or_create(
            title='Relational Algebra & SQL Cheat Sheet',
            subject=bca202,
            faculty=fac_priya,
            defaults={
                'description': 'Quick reference guide for complex SQL queries, JOIN operations, and indexing.',
                'material_type': 'PDF',
                'is_active': True
            }
        )

        # 9. Seed Weekly Timetable
        timetable_slots = [
            # BCA Sem 2
            {'program': programs_dict['BCA'], 'semester': 2, 'subject': bca201, 'faculty': fac_rajesh, 'day': 'Monday', 'start_time': datetime.time(9, 0), 'end_time': datetime.time(10, 0), 'room': 'Lab 201'},
            {'program': programs_dict['BCA'], 'semester': 2, 'subject': bca202, 'faculty': fac_priya, 'day': 'Monday', 'start_time': datetime.time(10, 0), 'end_time': datetime.time(11, 0), 'room': 'Room 304'},
            {'program': programs_dict['BCA'], 'semester': 2, 'subject': bca201, 'faculty': fac_rajesh, 'day': 'Tuesday', 'start_time': datetime.time(9, 0), 'end_time': datetime.time(10, 0), 'room': 'Lab 201'},
            {'program': programs_dict['BCA'], 'semester': 2, 'subject': bca202, 'faculty': fac_priya, 'day': 'Wednesday', 'start_time': datetime.time(11, 0), 'end_time': datetime.time(12, 0), 'room': 'Room 304'},
            {'program': programs_dict['BCA'], 'semester': 2, 'subject': bca201, 'faculty': fac_rajesh, 'day': 'Thursday', 'start_time': datetime.time(14, 0), 'end_time': datetime.time(15, 0), 'room': 'Lab 201'},
            {'program': programs_dict['BCA'], 'semester': 2, 'subject': bca202, 'faculty': fac_priya, 'day': 'Friday', 'start_time': datetime.time(9, 0), 'end_time': datetime.time(10, 0), 'room': 'Room 304'},
        ]

        for ts in timetable_slots:
            Timetable.objects.get_or_create(
                program=ts['program'], semester=ts['semester'], day=ts['day'], start_time=ts['start_time'], defaults=ts
            )

        self.stdout.write(self.style.SUCCESS("CampusHub Phase 3 Complete Academic Data Seeding Finished Successfully!"))
