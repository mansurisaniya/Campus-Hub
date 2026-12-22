# CampusHub – Smart University Portal
## Team Work Division (Saniya & Rose)

This document defines the balanced **50% / 50%** module, feature, UI, testing, and documentation ownership between **Saniya** and **Rose** for the **CampusHub – Smart University Portal** project.

---

## 1. Summary Overview

| Team Member | Primary Focus Areas | Owned Apps / Modules |
| :--- | :--- | :--- |
| **Saniya** | Core Portal Architecture, Authentication & RBAC, Academic Operations, Admissions, Global UI & Branding | `campushub/` (Django config), `core`, `accounts`, `departments`, `academics`, `admissions`, Base UI & Logo Assets |
| **Rose** | AI Campus Assistant Chatbot, Grievance Redressal, Events, Placements, Chatbot UI & QA Testing | `campus_assistant`, `grievances`, `events`, `placements`, Assistant UI (`chat.html` / `chat.css` / `chat.js`), Node Prototype & QA Test Suites |

---

## 2. Detailed Module-Wise Responsibilities

### A. Saniya — Core Portal, Users, Academics, Admissions & Global Branding

1. **Django Project Setup & `core` App**
   - Project configuration (`campushub/settings.py`, `campushub/urls.py`, static/media routing).
   - Public portal pages: Home (`home.html`), About (`about.html`), and Contact (`contact.html` / `ContactMessage`).
   - Notices & Circulars (`Notice` model, priority/category filtering, notice management views).
   - Academic Calendar (`AcademicCalendarEvent` model & calendar forms/views).
   - Digital Document Center (`Document` model, restricted/public access, download tracking) and CMS `ContentBlock`.

2. **`accounts` App (Authentication, Profiles & Dashboards)**
   - User registration (`register.html`), login (`login.html`), and logout workflows.
   - `UserProfile` role management (`student`, `faculty`, `admin`), `StudentProfile`, and `FacultyProfile`.
   - Role-based dashboards (`dashboards/student.html`, `dashboards/faculty.html`, `dashboards/admin.html`).
   - Faculty Directory, Student Directory, and Academic Profile views.

3. **`departments` & `academics` Apps**
   - `Department` management (HOD, location, contact info, active courses).
   - `Program`, `Subject`, and `StudentSubjectEnrollment` models and listing/detail views.
   - Daily `Attendance` marking and student attendance views.
   - `Assignment` & `AssignmentSubmission` workflows, `StudyMaterial` uploads, and `Timetable` views.
   - `Examination`, `ExamSchedule`, `Marks` (automatic grade/grade-point calculation), admin result approval, performance analytics, and official `printable_result.html` transcript.
   - `Scholarship` & `ScholarshipApplication` workflows (student application + admin approval).

4. **`admissions` App**
   - Online application form (`Admission` model, marksheet/ID/photo validation).
   - Atomic application numbering (`ADM-YYYY-XXXXX`) and `AdmissionStatusHistory` audit trail.
   - Applicant status tracking (`track_status.html`), confirmation receipt (`confirmation.html`), and admin review/enrollment confirmation.

5. **Global UI, Branding & Architecture Docs**
   - Master layout (`templates/base.html`), navigation bar, footer, and global design system (`static/css/style.css`, `static/js/main.js`).
   - Official CampusHub branding assets (`static/images/campushub_logo.png`, `static/images/campushub_icon.png`, favicon integration).
   - System Use Case Diagram (`project_documentation/use_case_diagram.puml`).

---

### B. Rose — Campus Assistant Chatbot, Grievances, Events, Placements & QA

1. **`campus_assistant` App (AI Smart Helpdesk)**
   - Intent & topic routing engine (`campus_assistant/services.py`) supporting weighted keyword/phrase rules, fuzzy typo matching, and English + Hinglish queries.
   - Live database-backed Q&A for departments, course details, approximate fees (`_format_fee`), eligibility, intake, subjects, scholarships, exams, events, placements, faculty, and notices.
   - Multi-turn session context (`assistant_context`) for follow-up questions and course comparisons.
   - Admin-managed knowledge base (`CampusFAQ`) and `UnansweredQuery` tracking (`models.py`, `admin.py`).
   - AJAX JSON API endpoint (`views.py`: `chat_view`, `chat_api`) with input validation and session handling.

2. **Campus Assistant UI & Standalone Node Chatbot**
   - Interactive chat interface (`templates/campus_assistant/chat.html`), Quick Topics sidebar, Recent Chats history, and Light/Dark theme toggle (`static/campus_assistant/css/chat.css`, `chat.js`).
   - Standalone Node.js prototype (`campushub/server/server.js`, `campusData.js`, `chatbotEngine.js`, `campushub/public/`).

3. **`grievances` App (Student Grievance Redressal)**
   - `ComplaintCategory`, `IssueType`, and `Complaint` models with atomic tracking IDs (`CMP-YYYY-XXXXX`), safety flagging, and staff identity masking (`is_anonymous_to_assigned_staff`).
   - `ComplaintStatusHistory` and `ComplaintFollowUp` two-way communication threads.
   - Student complaint submission & tracking dashboards, Faculty assigned complaints view, and Admin grievance panel.

4. **`events` & `placements` Apps**
   - `Event` & `EventRegistration` models with capacity, deadline, and status validation, event posters, and student/admin event views.
   - `Company` & `Opportunity` models for campus placement and internship listings (`placements/`).

5. **Error Handling, Testing & Quality Assurance**
   - Custom error pages (`templates/errors/403.html`, `404.html`, `500.html`).
   - Automated unit & integration tests across modules (`campus_assistant/tests.py`, `grievances/tests.py`, `events/tests.py`, `academics/test_scholarship_workflow.py`, `qa_role_test.py`).
   - End-to-end API, RBAC, and UI responsiveness verification.

---

## 3. Joint / Shared Responsibilities

| Task | Description |
| :--- | :--- |
| **Database & Migrations** | Maintaining SQLite schema (`db.sqlite3`), Django migrations across all 9 apps, and role seed scripts (`setup_roles.py`, `audit_roles.py`). |
| **Cross-Module Integration** | Connecting `Department`, `Program`, and `StudentProfile` cleanly across Academics, Admissions, Grievances, Events, Placements, and Campus Assistant. |
| **Final Testing & Viva Prep** | Full regression testing (`python manage.py test`), UI walkthroughs, and final project documentation & presentation. |

---

## 4. Module Ownership Matrix

| App / Component | Owner | Co-Reviewer |
| :--- | :--- | :--- |
| `core` & `campushub` Config | Saniya | Rose |
| `accounts` (Auth & Dashboards) | Saniya | Rose |
| `departments` & `academics` | Saniya | Rose |
| `admissions` | Saniya | Rose |
| `campus_assistant` (AI Chatbot) | Rose | Saniya |
| `grievances` | Rose | Saniya |
| `events` & `placements` | Rose | Saniya |
| Global UI & Logo Branding | Saniya | Rose |
| Automated QA & Test Suites | Rose | Saniya |
