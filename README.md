# CampusHub – Smart University Portal

CampusHub is a unified, role-based university management web portal built with **Django** and **SQLite**. It brings together public university information, student and faculty academic workflows, online admissions, student grievance redressal, campus events, scholarship applications, and an integrated database-backed **Campus Assistant** chatbot in a single web application.

---

## Table of Contents

- [Main Features and Modules](#main-features-and-modules)
- [Technologies Used](#technologies-used)
- [Project Structure](#project-structure)
- [Installation and Setup (Windows)](#installation-and-setup-windows)
- [Running Migrations and Starting the Server](#running-migrations-and-starting-the-server)
- [Default Local URLs](#default-local-urls)
- [Important Database Setup Notes](#important-database-setup-notes)
- [Additional Project Notes](#additional-project-notes)

---

## Main Features and Modules

The portal is organized into 9 custom Django applications registered in `campushub/settings.py`:

### 1. Core & Public Information (`core`)
- Public **Home**, **About**, and **Contact** pages (with persisted `ContactMessage` submissions).
- **Notices & Circulars**: category/priority filtering, expiry tracking, file attachments, and staff management views.
- **Academic Calendar**: semester dates, holidays, examinations, and registration deadlines with department/program links.
- **Digital Document Center**: categorized university document uploads (syllabus, forms, regulations, circulars), optional restricted access for logged-in users, and download counting.
- **Content Blocks**: admin-managed informational blocks for fees, facilities, library, rules, and news.
- Custom **403**, **404**, and **500** error pages.

### 2. Accounts, Roles & Dashboards (`accounts`)
- User **Registration** (student and faculty self-registration; admin cannot be self-registered), **Login** (username or email), and **Logout**.
- Role-based access control using `UserProfile` (`student`, `faculty`, `admin`), plus `StudentProfile` and `FacultyProfile`.
- Dedicated dashboards:
  - **Student Dashboard**: CGPA, latest SGPA, earned credits, attendance percentage, pending assignments, today's timetable, upcoming exams, latest published results, and Chart.js visualizations (SGPA trend and grade distribution).
  - **Faculty Dashboard**: assigned subjects and exams, draft/submitted marks counts, pending assignment evaluations, today's lecture schedule, and assigned grievances.
  - **Admin Dashboard**: live database statistics for departments, programs, subjects, students, faculty, enrollments, attendance, exams, result approvals, admissions, grievances, notices, and documents.
- **Faculty Directory** (public), **Student Directory** (faculty/admin only), and **Academic Profile** view.

### 3. Departments (`departments`)
- Public department listing and detail pages with search, program counts, faculty counts, HOD information, contact details, vision/mission, location, and optional department images.

### 4. Academics, Examinations & Scholarships (`academics`)
- **Programs & Subjects** catalog (`Program`, `Subject`, `StudentSubjectEnrollment`).
- **Attendance**: faculty attendance marking and student attendance percentage views.
- **Assignments**: faculty creation and submission evaluation; student listing and file submission (with file format/size validation).
- **Study Materials**: faculty resource uploads and student downloads.
- **Timetable**: class schedule views for students and faculty.
- **Examinations & Results**: admin exam creation, exam scheduling, faculty marks entry (`internal`, `external`, `practical`), automatic total/grade/grade-point calculation, admin result approval, **Academic Performance Analytics** (Chart.js), student exam schedules/results, and **printable result cards**.
- **Scholarships**: student scholarship browsing, eligibility details, application submission (`ScholarshipApplication`), and admin application status management.

### 5. Online Admissions (`admissions`)
- Public admissions overview, **online application form** with department-dependent program loading (JSON API), and document uploads (`marksheet`, `identity_document`, `photograph`, `additional_document`).
- Atomic application numbering (`ADM-YYYY-XXXXX`) and `AdmissionStatusHistory` audit trail.
- Confirmation page and public **Application Status Tracker** verified by date of birth or registered email.
- Admin admissions dashboard, detailed review, document downloads, and enrollment workflow.

### 6. Student Grievance Redressal (`grievances`)
- Categorized complaint submission (`ComplaintCategory`, `IssueType`) with dynamic issue-type loading (JSON API), incident date validation, and attachment support.
- Atomic complaint numbering (`CMP-YYYY-XXXXX`), safety flagging, optional anonymity to assigned staff, status history tracking, and two-way `ComplaintFollowUp` messaging.
- Separate workflows for **Students** (dashboard, submit, track), **Faculty/Assigned Staff** (assigned tasks), and **Admins** (review, assign, update priority/status, resolve).

### 7. Campus Events (`events`)
- Public listing of published **upcoming** and **past** events with category filtering (`Seminar`, `Workshop`, `Technical`, `Cultural`, `Sports`, `Competition`, `Other`) and event detail pages.
- Event poster image validation (`JPG`, `JPEG`, `PNG`, `WEBP`, up to 5 MB).
- `Event` and `EventRegistration` models managed through Django Admin with validation for capacity, deadlines, and event status.

### 8. Campus Assistant (`campus_assistant`)
- Login-required interactive chat UI (`/assistant/`) with Quick Topics sidebar and recent chat history.
- AJAX JSON endpoint (`POST /assistant/api/`) backed by `campus_assistant/services.py` using weighted keyword/phrase routing, fuzzy matching, multi-turn session context, and live queries against the portal's SQLite database.
- Supports English and Hinglish campus queries across admissions, departments, courses, fees, scholarships, exams, calendar, events, facilities, library, faculty, rules, placements, and news.
- Admin-managed `CampusFAQ` entries and `UnansweredQuery` tracking.

### 9. Placements (`placements`)
- Data models (`Company`, `Opportunity`) for internship, full-time, and part-time opportunities with Django Admin registration and queries used by the Campus Assistant.
- *Note*: `placements/urls.py` is present in the project, but is not currently mounted in `campushub/urls.py`.

---

## Technologies Used

- **Backend**: Python (tested with `3.13.1`), Django (`6.0.7`)
- **Database**: SQLite 3 (via Django ORM, `db.sqlite3`)
- **Image Processing**: Pillow (`11.2.1`) for Django `ImageField` support
- **Frontend**: HTML5, CSS3, JavaScript (ES6+), Django Templates
- **UI & Visualization (CDN)**:
  - Bootstrap `5.3.3`
  - Bootstrap Icons `1.11.3`
  - Google Fonts (`Inter`)
  - Chart.js `4.4.1` (Student Dashboard and Academic Performance Analytics)
- **Standalone Prototype (Optional / Separate)**: Node.js & Express chatbot prototype under `campushub/server/` and `campushub/public/` (not required to run the Django portal)

---

## Project Structure

```text
CampusHub/
├── manage.py                       # Django CLI entry point
├── requirements.txt                # Python dependencies
├── README.md                       # Project documentation
├── db.sqlite3                      # SQLite database file
├── campushub/                      # Django project configuration package
│   ├── settings.py                 # Settings, apps, DB, static & media config
│   ├── urls.py                     # Root URL routing
│   ├── wsgi.py / asgi.py           # WSGI/ASGI entry points
│   ├── server/                     # Separate standalone Node.js chatbot prototype
│   └── public/                     # Static assets for the Node.js prototype
├── core/                           # Home, About, Contact, Notices, Calendar, Documents
├── accounts/                       # Auth, RBAC profiles, Dashboards, Directories
├── departments/                    # Academic departments catalog
├── academics/                      # Programs, Subjects, Attendance, Assignments,
│                                   # Materials, Timetable, Exams, Marks, Scholarships
├── admissions/                     # Online admissions & application tracking
├── grievances/                     # Student complaint & redressal workflow
├── events/                         # Campus events & registrations
├── placements/                     # Company & placement opportunity models
├── campus_assistant/               # Database-backed Campus Assistant chatbot
├── templates/                      # HTML templates (base layout + app templates)
├── static/                         # CSS, JS, images, demo files, event posters
├── media/                          # User-uploaded media and documents
└── project_documentation/          # Use case diagram & team documentation
```

---

## Installation and Setup (Windows)

### Prerequisites
- **Python 3.13** (current tested version: `3.13.1`) installed and added to `PATH`
- **pip** (included with Python)

### 1. Open the Project Root
Open **PowerShell** or **Command Prompt** and navigate to the Django project root (the folder containing `manage.py`):

```powershell
cd C:\Users\ADMIN\OneDrive\Documents\CampusHub
```

### 2. Create and Activate a Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once, or use Command Prompt with `.venv\Scripts\activate.bat`.

### 3. Install Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## Running Migrations and Starting the Server

### 1. Apply Database Migrations
```powershell
python manage.py migrate
```

### 2. (Optional) Create a Superuser for Django Admin
If you do not already have an administrator account:
```powershell
python manage.py createsuperuser
```

### 3. Start the Django Development Server
```powershell
python manage.py runserver
```

To verify the project configuration before running, you can optionally run:
```powershell
python manage.py check
```

---

## Default Local URLs

Once the server is running:

- **Portal Home**: `http://127.0.0.1:8000/`
- **Django Admin**: `http://127.0.0.1:8000/admin/`
- **Login**: `http://127.0.0.1:8000/accounts/login/`
- **Register**: `http://127.0.0.1:8000/accounts/register/`
- **Departments**: `http://127.0.0.1:8000/departments/`
- **Programs**: `http://127.0.0.1:8000/academics/programs/`
- **Admissions**: `http://127.0.0.1:8000/admissions/`
- **Notices**: `http://127.0.0.1:8000/notices/`
- **Academic Calendar**: `http://127.0.0.1:8000/academic-calendar/`
- **Document Center**: `http://127.0.0.1:8000/documents/`
- **Campus Events**: `http://127.0.0.1:8000/events/`
- **Grievances**: `http://127.0.0.1:8000/grievances/`
- **Campus Assistant** *(login required)*: `http://127.0.0.1:8000/assistant/`

---

## Important Database Setup Notes

- **Database Engine**: Configured in `campushub/settings.py` as SQLite (`django.db.backends.sqlite3`) pointing to `BASE_DIR / 'db.sqlite3'`.
- **Preserving Existing Data**: An existing `db.sqlite3` database (along with backup snapshots) is already present in the project root. Do **not** delete `db.sqlite3` if you want to keep existing accounts, departments, programs, events, notices, scholarships, and grievance records.
- **Applying Migrations**: Running `python manage.py migrate` safely applies pending schema/data migrations without erasing existing data. The project also includes data migrations for initial scholarships (`academics`) and complaint categories/issue types (`grievances`).
- **Fresh Database Setup**: If you start with a brand-new empty SQLite database:
  1. Run `python manage.py migrate` to create all tables and apply built-in data migrations.
  2. Optionally run `python manage.py seed_complaint_categories` to ensure grievance categories and issue types are seeded.
  3. Create an admin account with `python manage.py createsuperuser` and populate departments, programs, subjects, faculty/student profiles, events, notices, and FAQs via Django Admin.
- **Media Files**: Uploaded profile photos, admission documents, event posters, assignments, study materials, and circulars are stored under `media/` and served automatically while `DEBUG = True` in `campushub/settings.py`.

---

## Additional Project Notes

- **Development Configuration**: `campushub/settings.py` currently uses `DEBUG = True`, `ALLOWED_HOSTS = ['*']`, and an insecure development `SECRET_KEY`. Do not deploy these settings as-is to production.
- **External CDN Assets**: Bootstrap, Bootstrap Icons, Google Fonts (`Inter`), and Chart.js are loaded from CDNs, so an active internet connection is recommended for full styling and charts.
- **Standalone Node.js Prototype**: The `campushub/server/` and `campushub/public/` directories contain a separate Node.js/Express chatbot prototype with its own `package.json`. It is independent from the Django portal and is not needed to run `manage.py runserver`.
- **Utility & Test Scripts**: Root-level scripts (such as `setup_roles.py`, `audit_roles.py`, `fix_missing_posters.py`, and `test_*.py`) exist for local development and testing. Run Django's test suite with:
  ```powershell
  python manage.py test
  ```
