from difflib import get_close_matches
import re

from django.db.models import F, Prefetch, Q
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from academics.models import Examination, Program, Scholarship, Subject
from accounts.models import FacultyProfile
from core.models import AcademicCalendarEvent, ContentBlock, Document, Notice
from departments.models import Department
from events.models import Event
from placements.models import Opportunity

from .models import CampusFAQ, UnansweredQuery


# Weighted keyword/phrase rules for campus-wide topic routing.
# Whole-word matching prevents substring collisions (e.g., "coffee" != "fee").
TOPIC_RULES = {
    'greetings': {
        'phrases': ['good morning', 'good afternoon', 'good evening', 'how are you', 'kya haal'],
        'words': {'hi', 'hello', 'hey', 'hii', 'hlo', 'namaste', 'greetings', 'yo'},
        'weight': 2,
    },
    'thanks': {
        'phrases': ['thank you', 'thanks a lot', 'shukriya'],
        'words': {'thanks', 'thank', 'thx', 'dhanyawad', 'bye', 'goodbye'},
        'weight': 2,
    },
    'help': {
        'phrases': ['what can you do', 'how can you help', 'kya kar sakte ho', 'help me'],
        'words': {'help', 'menu', 'topics', 'options', 'commands'},
        'weight': 2,
    },
    'admissions': {
        'phrases': [
            'apply for admission', 'admission process', 'admission kaise',
            'apply online', 'eligibility criteria', 'kaise apply', 'admission kab',
            'documents required', 'required documents',
        ],
        'words': {
            'admission', 'admissions', 'admit', 'enroll', 'enrollment',
            'intake', 'seat', 'seats', 'eligibility', 'eligible', 'qualification', 'criteria',
        },
        'weight': 3,
    },
    'departments': {
        'phrases': [
            'departments & courses', 'courses & programs', 'degree programs', 'which courses',
            'which course', 'which department', 'all courses', 'all departments',
            'ug courses', 'pg courses', 'undergraduate courses', 'postgraduate courses',
            'kismai konsa', 'kisme konsa', 'konsa course', 'kaunsa course',
            'konse course', 'kaunse course', 'konse dept', 'kaunse dept',
            'kis dept', 'kis department', 'konsa dept', 'kaunsa dept',
            'kaha run', 'kahan run', 'kaha chalta', 'kahan chalta',
            'kaha chlra', 'kahan chlra', 'department location', 'course location',
            'head of department', 'kitne saal', 'how many seats',
        ],
        'words': {
            'department', 'departments', 'dept', 'depts', 'school',
            'course', 'courses', 'program', 'programs', 'branch', 'branches',
            'degree', 'degrees', 'subjects', 'subject', 'curriculum',
            'hod', 'duration', 'undergraduate', 'postgraduate', 'diploma', 'phd',
        },
        'weight': 3,
    },
    'scholarships': {
        'phrases': ['scholarship eligibility', 'financial aid', 'scholarship kaise'],
        'words': {'scholarship', 'scholarships', 'stipend', 'fellowship', 'waiver', 'funding', 'merit'},
        'weight': 4,
    },
    'fees': {
        'phrases': [
            'fee structure', 'fees structure', 'fees & payments', 'tuition fee', 'tuition fees',
            'fees kitni', 'kitni fees', 'fee kitni', 'kitni fee', 'konsi fee',
            'course fee', 'course fees', 'department fee', 'dept fee',
            'lowest fee', 'highest fee', 'sabse kam fee', 'sabse zyada fee',
        ],
        'words': {'fee', 'fees', 'tuition', 'payment', 'payments', 'cost', 'charges', 'billing', 'cheapest', 'affordable', 'budget'},
        'weight': 4,
    },
    'exams': {
        'phrases': ['exam schedule', 'exam dates', 'upcoming exams', 'date sheet', 'datesheet', 'mid term', 'end semester'],
        'words': {'exam', 'exams', 'examination', 'examinations', 'pariksha'},
        'weight': 3,
    },
    'about': {
        'phrases': [
            'campushub', 'about campushub', 'about university', 'about college', 'about campus',
            'about portal', 'university overview', 'tell me about campushub',
            'tell me about the university', 'campushub kya hai',
        ],
        'words': {'university', 'overview'},
        'weight': 3,
    },
    'calendar': {
        'phrases': ['academic calendar', 'holiday list', 'semester start', 'semester end'],
        'words': {'calendar', 'holiday', 'holidays', 'vacation', 'semester', 'schedule'},
        'weight': 3,
    },
    'events': {
        'phrases': ['events & activities', 'upcoming events', 'campus events', 'college fest'],
        'words': {'event', 'events', 'activities', 'activity', 'workshop', 'workshops', 'seminar', 'seminars', 'fest', 'competition'},
        'weight': 3,
    },
    'facilities': {
        'phrases': ['campus facilities', 'hostel facility', 'sports complex'],
        'words': {'facility', 'facilities', 'hostel', 'hostels', 'gym', 'cafeteria', 'canteen', 'lab', 'labs', 'wifi', 'transport', 'bus', 'medical'},
        'weight': 3,
    },
    'library': {
        'phrases': ['library information', 'library timing', 'library hours', 'book issue'],
        'words': {'library', 'book', 'books', 'catalog', 'borrow', 'reading'},
        'weight': 4,
    },
    'faculty': {
        'phrases': ['faculty information', 'faculty directory', 'teaching staff'],
        'words': {'faculty', 'professor', 'professors', 'teacher', 'teachers', 'staff', 'lecturer', 'dr'},
        'weight': 3,
    },
    'rules': {
        'phrases': ['rules & regulations', 'code of conduct', 'university policy', 'dress code'],
        'words': {'rule', 'rules', 'regulation', 'regulations', 'policy', 'policies', 'guideline', 'guidelines', 'discipline', 'ragging'},
        'weight': 3,
    },
    'documents': {
        'phrases': ['document center', 'university forms', 'download syllabus', 'official circulars'],
        'words': {'document', 'documents', 'syllabus', 'syllabi', 'pdf', 'forms', 'download'},
        'weight': 4,
    },
    'career': {
        'phrases': ['career & placements', 'placement cell', 'job openings', 'internship opportunities'],
        'words': {'career', 'careers', 'placement', 'placements', 'job', 'jobs', 'internship', 'internships', 'company', 'companies', 'recruiter', 'salary', 'package'},
        'weight': 4,
    },
    'news': {
        'phrases': ['achievements & news', 'university news', 'latest notices', 'circulars'],
        'words': {'news', 'notice', 'notices', 'circular', 'circulars', 'announcement', 'announcements', 'achievement', 'achievements', 'updates'},
        'weight': 3,
    },
    'contact': {
        'phrases': ['contact us', 'help desk', 'grievance portal', 'support email', 'phone number', 'email id'],
        'words': {'contact', 'phone', 'email', 'helpline', 'grievance', 'complaint', 'address', 'office', 'number'},
        'weight': 3,
    },
}

# Soft/Hinglish helper signals kept outside FUZZY_VOCAB_MAP so they never cause false typo matches
# and stay low-weight compared to domain-specific keywords (e.g., "where is hostel" -> facilities).
SOFT_TOPIC_SIGNALS = {
    'departments': {
        'words': {'location', 'located', 'where', 'kaha', 'kahan', 'kidhar', 'block', 'floor', 'tower', 'building', 'chlra', 'chalta', 'run', 'running', 'ug', 'pg', 'saal', 'years', 'year', 'compare', 'vs', 'versus'},
        'weight': 1,
    },
    'fees': {
        'words': {'kharcha', 'shulk', 'paisa', 'paise', 'sasta', 'mehenga'},
        'weight': 2,
    },
}

PERSONAL_PRONOUNS = {'my', 'mera', 'meri', 'mere'}
PERSONAL_ACADEMIC_WORDS = {
    'attendance', 'result', 'results', 'marks', 'grade', 'grades',
    'cgpa', 'gpa', 'timetable', 'assignment', 'assignments',
}
FOLLOWUP_PRONOUNS = {
    'it', 'its', 'this', 'that', 'iska', 'iski', 'iske',
    'yeh', 'ye', 'uska', 'uski', 'uske', 'wahan', 'there',
}
FOLLOWUP_ATTRIBUTE_WORDS = {
    'fee', 'fees', 'tuition', 'cost', 'eligibility', 'eligible', 'qualification',
    'criteria', 'location', 'located', 'where', 'kaha', 'kahan', 'hod', 'head',
    'seat', 'seats', 'intake', 'duration', 'saal', 'years', 'subject', 'subjects',
    'syllabus', 'curriculum', 'contact', 'email', 'phone', 'apply', 'admission',
    'exam', 'exams', 'career', 'placements',
}
OVERVIEW_OVERRIDE_WORDS = {'all', 'sabhi', 'sari', 'every', 'list', 'konsa', 'konse', 'kaunsa', 'kaunse', 'kismai', 'kisme'}
FOLLOWUP_FILLER_WORDS = {
    'what', 'is', 'are', 'the', 'a', 'an', 'of', 'for', 'in', 'to', 'and', 'or',
    'tell', 'me', 'about', 'show', 'give', 'please', 'pls', 'can', 'you',
    'kya', 'hai', 'hain', 'ka', 'ki', 'ke', 'ko', 'me', 'mein', 'batao', 'bataiye',
    'kitna', 'kitni', 'kitne', 'how', 'much', 'many', 'course', 'program',
}

GENERIC_DEPT_WORDS = {
    'department', 'dept', 'depts', 'school', 'studies', 'study', 'faculty',
    'center', 'centre', 'institute', 'college', 'and', 'the', 'for', 'of', 'in', 'at',
}

DEPT_TOKEN_ALIASES = {
    'cs': {'computer', 'science'},
    'cse': {'computer', 'science'},
    'mgmt': {'management'},
    'engg': {'engineering'},
    'comm': {'commerce'},
}

PROGRAM_FILLER_WORDS = {
    'of', 'in', 'and', 'the', 'for', 'bachelor', 'master',
}

PROGRAM_ACRONYM_ALIASES = {
    'ai': {'artificial', 'intelligence'},
    'ml': {'machine', 'learning'},
    'aiml': {'artificial', 'intelligence', 'machine', 'learning'},
    'cs': {'computer', 'science'},
    'cse': {'computer', 'science'},
    'ds': {'data', 'science'},
}

FACULTY_STOP_WORDS = {
    'faculty', 'professor', 'professors', 'teacher', 'teachers', 'staff', 'lecturer',
    'sir', 'mam', 'madam', 'hod', 'head', 'department', 'dept', 'school', 'location',
    'located', 'where', 'kaha', 'kahan', 'who', 'kaun', 'kon', 'hai', 'hain', 'and',
    'the', 'for', 'of', 'in', 'info', 'information', 'details', 'list', 'directory',
}

_DEGREE_PATTERNS = [
    (re.compile(r'\bb\s*\.\s*tech\b|\bb\s+tech\b'), 'btech'),
    (re.compile(r'\bm\s*\.\s*tech\b|\bm\s+tech\b'), 'mtech'),
    (re.compile(r'\bb\s*\.\s*sc\b|\bb\s+sc\b'), 'bsc'),
    (re.compile(r'\bm\s*\.\s*sc\b|\bm\s+sc\b'), 'msc'),
    (re.compile(r'\bb\s*\.\s*com\b|\bb\s+com\b'), 'bcom'),
    (re.compile(r'\bm\s*\.\s*com\b|\bm\s+com\b'), 'mcom'),
    (re.compile(r'\bb\s*\.\s*c\s*\.\s*a\b|\bb\s+c\s+a\b'), 'bca'),
    (re.compile(r'\bm\s*\.\s*c\s*\.\s*a\b|\bm\s+c\s+a\b'), 'mca'),
    (re.compile(r'\bb\s*\.\s*b\s*\.\s*a\b|\bb\s+b\s+a\b'), 'bba'),
    (re.compile(r'\bm\s*\.\s*b\s*\.\s*a\b|\bm\s+b\s+a\b'), 'mba'),
    (re.compile(r'\bb\s*\.\s*a\b\.?|\bb\s+a\b'), 'ba'),
    (re.compile(r'\bm\s*\.\s*a\b\.?|\bm\s+a\b'), 'ma'),
    (re.compile(r'\bph\s*\.\s*d\b|\bph\s+d\b'), 'phd'),
]

# Build fuzzy vocabulary from long domain keywords (>= 5 chars) so typos match cleanly
# without falsely matching short unrelated words (like "coffee" -> "fee").
FUZZY_VOCAB_MAP = {}
for _topic, _rule in TOPIC_RULES.items():
    for _word in _rule['words']:
        if len(_word) >= 5:
            FUZZY_VOCAB_MAP[_word] = _topic

TOPIC_SUGGESTIONS = {
    'greetings': ['Admissions', 'Departments & Courses', 'Fees & Payments', 'Upcoming Events'],
    'thanks': ['Admissions', 'Scholarships', 'Campus Facilities'],
    'help': ['Admissions', 'Fees & Payments', 'Scholarships', 'Career & Placements'],
    'admissions': ['Fees & Payments', 'Scholarships', 'Departments & Courses'],
    'departments': ['Admissions', 'Fees & Payments', 'Faculty Information'],
    'scholarships': ['Admissions', 'Fees & Payments', 'Academic Calendar'],
    'fees': ['Scholarships', 'Admissions', 'Departments & Courses'],
    'calendar': ['Events & Activities', 'Admissions', 'Rules & Regulations'],
    'events': ['Academic Calendar', 'Achievements & News', 'Campus Facilities'],
    'facilities': ['Library Information', 'Rules & Regulations', 'Contact Support'],
    'library': ['Document Center', 'Campus Facilities', 'Rules & Regulations'],
    'faculty': ['Departments & Courses', 'Admissions', 'Contact Support'],
    'rules': ['Document Center', 'Library Information', 'Campus Facilities'],
    'documents': ['Rules & Regulations', 'Academic Calendar', 'Admissions'],
    'career': ['Departments & Courses', 'Faculty Information', 'Achievements & News'],
    'news': ['Events & Activities', 'Academic Calendar', 'Scholarships'],
    'contact': ['Admissions', 'Campus Facilities', 'Rules & Regulations'],
    'exams': ['Academic Calendar', 'Departments & Courses', 'Rules & Regulations'],
    'about': ['Departments & Courses', 'Admissions', 'Scholarships', 'Campus Facilities'],
    'faq': ['Admissions', 'Campus Facilities', 'Contact Support'],
    'other': ['Admissions', 'Departments & Courses', 'Scholarships', 'Career & Placements'],
}


def _safe_url(name: str) -> str:
    try:
        return reverse(name)
    except NoReverseMatch:
        return ''


def _topic_links(topic: str) -> list:
    mapping = {
        'admissions': [
            ('Admissions Overview', 'admissions:overview'),
            ('Apply Online', 'admissions:apply'),
            ('Track Application', 'admissions:track'),
        ],
        'departments': [
            ('Departments', 'departments:department_list'),
            ('Degree Programs', 'academics:program_list'),
        ],
        'scholarships': [
            ('View Scholarships', 'academics:scholarship_list'),
        ],
        'fees': [
            ('Degree Programs', 'academics:program_list'),
            ('Scholarships', 'academics:scholarship_list'),
        ],
        'calendar': [
            ('Academic Calendar', 'core:academic_calendar'),
        ],
        'events': [
            ('Campus Events', 'events:event_list'),
        ],
        'facilities': [
            ('About CampusHub', 'core:about'),
            ('Contact Us', 'core:contact'),
        ],
        'library': [
            ('Document Center', 'core:document_list'),
        ],
        'faculty': [
            ('Faculty Directory', 'accounts:faculty_directory'),
            ('Departments', 'departments:department_list'),
        ],
        'rules': [
            ('Document Center', 'core:document_list'),
        ],
        'documents': [
            ('Open Document Center', 'core:document_list'),
        ],
        'career': [
            ('Departments', 'departments:department_list'),
            ('Notices', 'core:notice_list'),
        ],
        'news': [
            ('All Notices & Circulars', 'core:notice_list'),
        ],
        'contact': [
            ('Contact Form', 'core:contact'),
            ('Departments', 'departments:department_list'),
        ],
        'exams': [
            ('Degree Programs', 'academics:program_list'),
            ('Academic Calendar', 'core:academic_calendar'),
        ],
        'about': [
            ('About CampusHub', 'core:about'),
            ('Departments', 'departments:department_list'),
            ('Admissions Overview', 'admissions:overview'),
        ],
    }
    links = []
    for label, route in mapping.get(topic, []):
        url = _safe_url(route)
        if url:
            links.append({'label': label, 'url': url})
    return links


def _truncate(text: str, limit: int = 120) -> str:
    cleaned = ' '.join((text or '').split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit].rstrip() + '...'


def _normalize_query(text: str) -> str:
    lowered = (text or '').lower().strip()
    for pattern, repl in _DEGREE_PATTERNS:
        lowered = pattern.sub(repl, lowered)
    return lowered


def _tokenize(text: str) -> set:
    return set(re.findall(r'[a-z0-9]+', _normalize_query(text)))


def _find_matching_faq(question: str):
    q = question.lower()
    tokens = _tokenize(q)
    best_faq = None
    best_score = 0

    for faq in CampusFAQ.objects.filter(is_active=True):
        raw_keywords = [k.strip().lower() for k in faq.keywords.split(',') if k.strip()]
        score = 0
        for kw in raw_keywords:
            if ' ' in kw and kw in q:
                score += 6
            elif kw in tokens:
                score += 4
        if score > best_score:
            best_score = score
            best_faq = faq

    return best_faq, best_score


def _is_personal_portal_query(q: str, tokens: set) -> bool:
    has_personal_pronoun = bool(tokens & PERSONAL_PRONOUNS)
    has_personal_academic = bool(tokens & PERSONAL_ACADEMIC_WORDS)
    if has_personal_pronoun and has_personal_academic:
        return True
    if 'application status' in q and has_personal_pronoun:
        return True
    return False


def _is_followup_question(question: str, tokens: set) -> bool:
    if tokens & OVERVIEW_OVERRIDE_WORDS:
        return False
    if tokens & FOLLOWUP_PRONOUNS:
        return True
    if not (len(tokens) <= 5 and (tokens & FOLLOWUP_ATTRIBUTE_WORDS)):
        return False
    # If the user named another specific subject/course token (e.g. "fee of aiml"), don't reuse old context
    unknown_tokens = tokens - FOLLOWUP_ATTRIBUTE_WORDS - FOLLOWUP_FILLER_WORDS
    return not unknown_tokens


def _extract_fee_budget(question: str):
    q = _normalize_query(question).replace(',', '')
    match = re.search(
        r'(?:under|below|less than|within|upto|up to|max)\s*(?:rs\.?|inr|₹)?\s*(\d{4,7})'
        r'|(?:rs\.?|inr|₹)?\s*(\d{4,7})\s*(?:se kam|ke andar|or less)',
        q,
    )
    if not match:
        return None
    raw_num = match.group(1) or match.group(2)
    try:
        return int(raw_num)
    except (TypeError, ValueError):
        return None


def _detect_sub_intent(question: str, prog_count: int = 0) -> str:
    q = _normalize_query(question)
    tokens = _tokenize(question)

    if prog_count >= 2 and (tokens & {'vs', 'versus', 'compare', 'difference', 'better'}):
        return 'compare'
    if tokens & {'subject', 'subjects', 'curriculum', 'syllabus', 'syllabi', 'padhate'}:
        return 'subjects'
    if (tokens & {'hod', 'chairman', 'dean'}) or 'head of department' in q:
        if tokens & {'location', 'where', 'kaha', 'kahan'}:
            return 'location_and_hod'
        return 'hod'
    if tokens & {'eligibility', 'eligible', 'qualification', 'criteria', 'requirement', 'requirements', 'chahiye'}:
        return 'eligibility'
    if (tokens & {'intake', 'seat', 'seats', 'capacity'}) or 'how many seats' in q:
        return 'intake'
    if (tokens & {'duration', 'saal'}) or 'how many years' in q or 'kitne saal' in q:
        return 'duration'
    if (tokens & {'location', 'located', 'where', 'kaha', 'kahan', 'kidhar', 'block', 'floor', 'tower', 'building', 'venue'}) and not (
        tokens & {'course', 'courses', 'program', 'programs', 'fee', 'fees'}
    ):
        return 'location'
    if tokens & {'contact', 'email', 'phone', 'number', 'helpline'}:
        return 'contact'
    return 'overview'


def detect_topic(question: str) -> str:
    """Detect the best-matching campus topic using weighted phrases, tokens, and typo tolerance."""
    q = _normalize_query(question)
    tokens = _tokenize(question)

    if _is_personal_portal_query(q, tokens):
        return 'other'

    best_topic = 'other'
    best_score = 0

    for topic, rule in TOPIC_RULES.items():
        score = 0
        for phrase in rule['phrases']:
            if phrase in q:
                score += rule['weight'] + 2
        matched_words = tokens & rule['words']
        score += len(matched_words) * rule['weight']

        soft = SOFT_TOPIC_SIGNALS.get(topic)
        if soft:
            score += len(tokens & soft['words']) * soft['weight']

        if topic == 'fees' and _extract_fee_budget(question) is not None:
            score += 5

        if score > best_score:
            best_score = score
            best_topic = topic

    if best_topic != 'other':
        return best_topic

    # Typo tolerance via fuzzy matching on tokens >= 5 chars
    vocab_keys = list(FUZZY_VOCAB_MAP.keys())
    for token in tokens:
        if len(token) >= 5:
            matches = get_close_matches(token, vocab_keys, n=1, cutoff=0.8)
            if matches:
                return FUZZY_VOCAB_MAP[matches[0]]

    if 'how to apply' in q or 'apply' in tokens:
        return 'admissions'

    # Entity fallback: if user mentions a program/department/faculty directly
    if _find_matching_programs(question).exists():
        return 'departments'
    if _find_matching_departments(question).exists():
        return 'departments'
    if _find_matching_faculty(question).exists():
        return 'faculty'

    return 'other'


def _expand_dept_tokens(tokens: set) -> set:
    expanded = set(tokens)
    for tok in tokens:
        if tok in DEPT_TOKEN_ALIASES:
            expanded.update(DEPT_TOKEN_ALIASES[tok])
    return expanded


def _find_matching_departments(question: str):
    q = _normalize_query(question)
    tokens = _tokenize(question)
    expanded_tokens = _expand_dept_tokens(tokens)

    candidates = []
    for dept in Department.objects.filter(is_active=True):
        code_lower = dept.code.lower()
        code_parts = [p for p in re.split(r'[^a-z0-9]+', code_lower) if p]
        name_words = {
            w for w in _tokenize(dept.name)
            if len(w) > 2 and w not in GENERIC_DEPT_WORDS
        }

        code_match = (
            code_lower in tokens
            or (len(code_parts) >= 2 and all(p in tokens for p in code_parts))
        )
        full_name_match = dept.name.lower() in q
        matched_words = name_words & expanded_tokens

        loc_match = False
        if dept.location:
            loc_lower = dept.location.lower()
            loc_tokens = [
                w for w in _tokenize(dept.location)
                if len(w) > 2 and w not in {'floor', 'room', '1st', '2nd', '3rd', '4th', '5th'}
            ]
            matched_loc = [w for w in loc_tokens if w in tokens]
            if (
                loc_lower in q
                or (len(loc_tokens) >= 2 and len(matched_loc) >= 2)
                or (len(loc_tokens) == 1 and len(matched_loc) == 1)
            ):
                loc_match = True

        hod_match = False
        if dept.head_of_department:
            hod_tokens = [
                w for w in _tokenize(dept.head_of_department)
                if len(w) > 2 and w not in {'prof', 'mrs', 'shri'}
            ]
            if len(hod_tokens) >= 2 and all(w in tokens for w in hod_tokens):
                hod_match = True

        if not (code_match or full_name_match or matched_words or loc_match or hod_match):
            continue

        is_complete_name_match = bool(name_words) and len(matched_words) == len(name_words)
        is_strong = code_match or full_name_match or loc_match or hod_match or is_complete_name_match
        candidates.append({
            'id': dept.id,
            'matched_words': matched_words,
            'is_strong': is_strong,
            'is_direct': code_match or full_name_match or loc_match or hod_match,
        })

    if not candidates:
        return Department.objects.none()

    # Drop partial name-only matches when at least one strong/complete match exists
    has_strong = any(c['is_strong'] for c in candidates)
    filtered = [c for c in candidates if c['is_strong'] or not has_strong]

    # Drop subset name-only matches (e.g. "Computer Science" should not also match "School of Science")
    final_ids = []
    for c in filtered:
        if not c['is_direct'] and any(
            other['id'] != c['id']
            and c['matched_words']
            and c['matched_words'] < other['matched_words']
            for other in filtered
        ):
            continue
        final_ids.append(c['id'])

    return Department.objects.filter(id__in=final_ids, is_active=True)


def _token_matches_code_part(part: str, tokens: set) -> bool:
    if part in tokens:
        return True
    if len(part) >= 3:
        return any(tok.startswith(part) for tok in tokens)
    return False


def _find_matching_programs(question: str):
    q = _normalize_query(question)
    tokens = _tokenize(question)
    q_norm = re.sub(r'[^a-z0-9]', '', q)

    expanded_tokens = set(tokens)
    for tok in tokens:
        if tok in PROGRAM_ACRONYM_ALIASES:
            expanded_tokens.update(PROGRAM_ACRONYM_ALIASES[tok])

    all_depts = list(Department.objects.filter(is_active=True))
    dept_core_words = set()
    for dept in all_depts:
        dept_core_words.update(
            w for w in _tokenize(dept.name)
            if len(w) > 2 and w not in GENERIC_DEPT_WORDS
        )

    matched_depts = _find_matching_departments(question)
    dept_explicitly_queried = matched_depts.exists() and bool(
        tokens & {'department', 'dept', 'depts', 'school', 'hod', 'location'}
    )

    matched_ids = []
    for prog in Program.objects.filter(is_active=True).select_related('department'):
        code_lower = prog.code.lower()
        code_parts = [p for p in re.split(r'[^a-z0-9]+', code_lower) if p]
        code_norm = ''.join(code_parts)
        prog_norm_text = _normalize_query(prog.name)
        name_norm = re.sub(r'[^a-z0-9]', '', prog_norm_text)

        core_words = [
            w for w in _tokenize(prog_norm_text)
            if len(w) > 1 and w not in PROGRAM_FILLER_WORDS
        ]
        spec_words = [
            w for w in core_words
            if len(w) > 3 and w not in dept_core_words
            and w not in {'btech', 'mtech', 'bsc', 'msc', 'bca', 'mca', 'bba', 'mba', 'bcom', 'mcom', 'phd', 'diploma', 'applications', 'administration'}
        ]

        exact_code = bool(re.search(rf'(?<![a-z0-9]){re.escape(code_lower)}(?![a-z0-9])', q))
        parts_match = bool(code_parts) and all(_token_matches_code_part(p, tokens) for p in code_parts)
        compact_code = len(code_norm) >= 3 and code_norm in q_norm
        full_name_match = bool(name_norm) and name_norm in q_norm
        all_core_match = bool(core_words) and all(w in expanded_tokens for w in core_words)

        # If user explicitly asked about a department (e.g., "Computer Science department courses"),
        # don't narrow all_core_match onto a single program unless a program code/degree token was given.
        if dept_explicitly_queried and not (exact_code or parts_match or compact_code or full_name_match):
            prog_degree_tokens = {'btech', 'mtech', 'bsc', 'msc', 'bca', 'mca', 'bba', 'mba', 'bcom', 'mcom', 'ba', 'ma', 'phd', 'diploma'}
            if not (tokens & prog_degree_tokens):
                all_core_match = False

        spec_match = (
            not dept_explicitly_queried
            and bool(spec_words)
            and any(w in expanded_tokens for w in spec_words)
        )

        if exact_code or parts_match or compact_code or full_name_match or all_core_match or spec_match:
            matched_ids.append(prog.id)

    return Program.objects.filter(id__in=matched_ids, is_active=True).select_related('department')


def _filter_programs_by_degree(question: str, queryset):
    tokens = _tokenize(question)
    wants_ug = bool(tokens & {'ug', 'undergraduate'})
    wants_pg = bool(tokens & {'pg', 'postgraduate'})
    if wants_ug and not wants_pg:
        return queryset.filter(degree_type='UG')
    if wants_pg and not wants_ug:
        return queryset.filter(degree_type='PG')
    if 'diploma' in tokens:
        return queryset.filter(degree_type='Diploma')
    if tokens & {'phd', 'doctorate'}:
        return queryset.filter(degree_type='Doctorate')
    if 'msc' in tokens:
        return queryset.filter(Q(code__istartswith='MSC') | Q(name__icontains='MSc') | Q(name__icontains='Master of Science'))
    if 'bsc' in tokens:
        return queryset.filter(Q(code__istartswith='BSC') | Q(name__icontains='BSc') | Q(name__icontains='Bachelor of Science'))
    if 'ba' in tokens:
        return queryset.filter(Q(code__istartswith='BA-') | Q(code__iexact='BA') | Q(name__icontains='Bachelor of Arts'))
    if 'ma' in tokens:
        return queryset.filter(Q(code__istartswith='MA-') | Q(code__iexact='MA') | Q(name__icontains='Master of Arts'))
    if 'btech' in tokens:
        return queryset.filter(Q(code__istartswith='BTECH') | Q(name__icontains='B.Tech') | Q(name__icontains='BTech'))
    if 'mtech' in tokens:
        return queryset.filter(Q(code__istartswith='MTECH') | Q(name__icontains='M.Tech') | Q(name__icontains='MTech'))
    return queryset


def _find_matching_faculty(question: str):
    dept_words = set()
    for dept in Department.objects.filter(is_active=True):
        dept_words.update(_tokenize(dept.name))

    tokens = [
        t for t in _tokenize(question)
        if len(t) > 2 and t not in FACULTY_STOP_WORDS and t not in dept_words
    ]
    if not tokens:
        return FacultyProfile.objects.none()
    query = Q()
    for token in tokens:
        query |= Q(user__first_name__icontains=token) | Q(user__last_name__icontains=token) | Q(specialization__icontains=token)
    return FacultyProfile.objects.filter(is_active=True).filter(query).select_related('user', 'department')


def _greetings_info() -> str:
    return (
        "Hello! Welcome to CampusHub Assistant.\n"
        "You can ask me about Admissions, Departments & Courses, Fee Structure, Scholarships, "
        "Academic Calendar, Campus Events, Facilities, Library, Faculty, Rules, Placements, or Notices."
    )


def _thanks_info() -> str:
    return "You're welcome! Let me know anytime if you need more information about CampusHub."


def _help_info() -> str:
    return (
        "Here is what I can help you with:\n"
        "• Admissions & Eligibility\n"
        "• Departments, Programs & Fee Structure\n"
        "• Scholarships & Deadlines\n"
        "• Academic Calendar & Upcoming Events\n"
        "• Campus Facilities, Library & Rules\n"
        "• Document Center, Faculty Directory & Placements\n"
        "• Latest University Notices & Contact Support"
    )


def _format_fee(amount) -> str:
    return f"₹{amount:,.2f} (approx.)"


def _format_dept_meta(dept) -> str:
    parts = []
    if dept.location:
        parts.append(f"Location: {dept.location}")
    if dept.head_of_department:
        parts.append(f"HOD: {dept.head_of_department}")
    return " | ".join(parts)


def _format_dept_contact(dept) -> str:
    parts = []
    if dept.email:
        parts.append(dept.email)
    if dept.phone:
        parts.append(dept.phone)
    return f"Contact: {' | '.join(parts)}" if parts else ""


def _format_subjects_summary(program, max_items: int = 12) -> str:
    subjects = list(
        Subject.objects.filter(program=program, is_active=True)
        .order_by('semester', 'code')
    )
    if not subjects:
        return ""
    grouped = {}
    for subj in subjects[:max_items]:
        grouped.setdefault(subj.semester, []).append(f"{subj.code} ({subj.name})")
    sem_parts = [f"Sem {sem}: {', '.join(items)}" for sem, items in sorted(grouped.items())]
    extra = f" (+{len(subjects) - max_items} more)" if len(subjects) > max_items else ""
    return f"Subjects: {' | '.join(sem_parts)}{extra}"


def _format_program_entry(
    prog,
    include_dept: bool = True,
    include_eligibility: bool = True,
    include_subjects: bool = False,
) -> str:
    lines = [f"• {prog.name} ({prog.code}) – {prog.get_degree_type_display()}"]
    if include_dept and prog.department:
        dept_line = f"  Department: {prog.department.name} ({prog.department.code})"
        meta = _format_dept_meta(prog.department)
        if meta:
            dept_line += f" | {meta}"
        lines.append(dept_line)
        contact = _format_dept_contact(prog.department)
        if contact:
            lines.append(f"  {contact}")
    lines.append(
        f"  Fee: {_format_fee(prog.fees)} | Duration: {prog.duration} | Intake: {prog.intake}"
    )
    if include_eligibility and prog.eligibility:
        lines.append(f"  Eligibility: {_truncate(prog.eligibility, 120)}")
    if include_subjects:
        subj_line = _format_subjects_summary(prog)
        if subj_line:
            lines.append(f"  {subj_line}")
    return "\n".join(lines)


def _resolve_programs_for_question(
    question: str,
    forced_progs=None,
    forced_depts=None,
):
    """Return (matched_progs_qs, matched_depts_qs, is_filtered) for a question."""
    matched_progs = forced_progs if forced_progs is not None else _find_matching_programs(question)
    if matched_progs.exists():
        return matched_progs, Department.objects.none(), True

    matched_depts = forced_depts if forced_depts is not None else _find_matching_departments(question)
    base_qs = Program.objects.filter(is_active=True).select_related('department')
    if matched_depts.exists():
        dept_progs = _filter_programs_by_degree(question, base_qs.filter(department__in=matched_depts))
        return dept_progs, matched_depts, True

    degree_progs = _filter_programs_by_degree(question, base_qs)
    is_filtered = degree_progs.count() != base_qs.count()
    return degree_progs, Department.objects.none(), is_filtered


def _admissions_info(question: str = '', forced_progs=None, forced_depts=None) -> str:
    tokens = _tokenize(question)
    progs, matched_depts, is_filtered = _resolve_programs_for_question(
        question, forced_progs=forced_progs, forced_depts=forced_depts,
    )

    if not progs.exists():
        if matched_depts.exists():
            dept_names = ", ".join(d.name for d in matched_depts)
            return f"No active programs are currently listed for admission under {dept_names}. Please check the Admissions section on the portal."
        return "No active programs are currently listed for admission. Please check the Admissions section on the portal."

    lines = [
        "Admissions Overview:",
        "1. Review program eligibility, fees, and department details below.",
        "2. Submit the online form at Admissions → Apply Online.",
        "3. Track your application status anytime via Track Application.",
    ]

    if tokens & {'document', 'documents', 'marksheet', 'photo', 'photograph', 'id', 'required'}:
        lines.extend([
            "",
            "Required Documents for Admission:",
            "• 10th / 12th or Previous Degree Marksheet (PDF, JPG, or PNG)",
            "• Government ID / Student Identification",
            "• Recent Passport-Size Photograph",
            "• Optional Certificates / Achievement Documents",
        ])

    if is_filtered or not (tokens & {'document', 'documents'}):
        lines.extend(["", "Available Programs:"])
        for p in progs[:12]:
            lines.append(_format_program_entry(p, include_dept=True, include_eligibility=True))
    return "\n".join(lines)


def _format_targeted_program_answer(progs, sub_intent: str) -> str:
    if sub_intent == 'compare':
        lines = ["Program Comparison:"]
        for p in progs[:4]:
            dept_loc = f"{p.department.name} ({p.department.location})" if p.department and p.department.location else (p.department.name if p.department else 'TBA')
            lines.append(
                f"• {p.name} ({p.code}) – {p.get_degree_type_display()}\n"
                f"  Department & Location: {dept_loc}\n"
                f"  Fee: {_format_fee(p.fees)} | Duration: {p.duration} | Intake: {p.intake} seats\n"
                f"  Eligibility: {_truncate(p.eligibility, 120)}"
            )
            if p.career_opportunities:
                lines[-1] += f"\n  Career Scope: {_truncate(p.career_opportunities, 100)}"
        return "\n".join(lines)

    if sub_intent == 'hod':
        lines = ["Head of Department (HOD) Details:"]
        for p in progs:
            dept = p.department
            hod = dept.head_of_department or 'Not specified'
            loc = f" | Location: {dept.location}" if dept.location else ""
            contact = _format_dept_contact(dept)
            lines.append(
                f"• {p.name} ({p.code}) is under {dept.name} ({dept.code})\n"
                f"  HOD: {hod}{loc}" + (f"\n  {contact}" if contact else "")
            )
        return "\n".join(lines)

    if sub_intent in ('location', 'location_and_hod'):
        lines = ["Course Location & Department Details:"]
        for p in progs:
            dept = p.department
            loc = dept.location or 'Main Campus'
            hod = f" | HOD: {dept.head_of_department}" if dept.head_of_department else ""
            contact = _format_dept_contact(dept)
            lines.append(
                f"• {p.name} ({p.code}) runs under {dept.name} ({dept.code}) at {loc}{hod}\n"
                f"  Fee: {_format_fee(p.fees)} | Duration: {p.duration} | Intake: {p.intake}"
                + (f"\n  {contact}" if contact else "")
            )
        return "\n".join(lines)

    if sub_intent == 'eligibility':
        lines = ["Program Eligibility Criteria:"]
        for p in progs:
            lines.append(
                f"• {p.name} ({p.code}) – {p.get_degree_type_display()}\n"
                f"  Eligibility: {p.eligibility}\n"
                f"  Department: {p.department.name} ({p.department.code}) | Duration: {p.duration} | Fee: {_format_fee(p.fees)} | Intake: {p.intake} seats"
            )
        return "\n".join(lines)

    if sub_intent == 'intake':
        lines = ["Seat Intake Capacity:"]
        for p in progs:
            loc = f" ({p.department.location})" if p.department.location else ""
            lines.append(
                f"• {p.name} ({p.code}) has an intake of {p.intake} seats\n"
                f"  Department: {p.department.name}{loc} | Duration: {p.duration} | Fee: {_format_fee(p.fees)}"
            )
        return "\n".join(lines)

    if sub_intent == 'duration':
        lines = ["Program Duration:"]
        for p in progs:
            lines.append(
                f"• {p.name} ({p.code}) is a {p.duration} {p.get_degree_type_display()} program\n"
                f"  Department: {p.department.name} ({p.department.code}) | Fee: {_format_fee(p.fees)} | Intake: {p.intake} seats"
            )
        return "\n".join(lines)

    if sub_intent == 'subjects':
        lines = ["Course Curriculum & Subjects:"]
        for p in progs:
            subj_line = _format_subjects_summary(p, max_items=20)
            lines.append(
                f"• {p.name} ({p.code}) – {p.department.name} ({p.department.code})\n"
                f"  {subj_line or 'Subjects are currently being updated for this program.'}"
            )
        return "\n".join(lines)

    # Full rich course overview (includes description if 1-2 programs matched)
    include_subjects = progs.count() <= 2
    lines = ["Course & Department Details:"]
    for p in progs:
        entry = _format_program_entry(
            p,
            include_dept=True,
            include_eligibility=True,
            include_subjects=include_subjects,
        )
        if progs.count() == 1 and p.description:
            entry += f"\n  Overview: {_truncate(p.description, 160)}"
        lines.append(entry)
    return "\n".join(lines)


def _format_targeted_dept_answer(depts, sub_intent: str) -> str:
    if sub_intent in ('hod', 'location', 'location_and_hod'):
        lines = ["Department Location & Leadership:"]
        for dept in depts:
            loc = dept.location or 'Main Campus'
            hod = dept.head_of_department or 'TBA'
            contact = _format_dept_contact(dept)
            prog_names = ", ".join(f"{p.name} ({p.code})" for p in dept.programs.all()) or "No active courses listed yet"
            lines.append(
                f"• {dept.name} ({dept.code})\n"
                f"  HOD: {hod} | Location: {loc}"
                + (f"\n  {contact}" if contact else "")
                + f"\n  Courses: {prog_names}"
            )
        return "\n".join(lines)
    return ""


def _departments_info(question: str = '', forced_progs=None, forced_depts=None) -> str:
    tokens = _tokenize(question)
    wants_subjects = bool(tokens & {'subject', 'subjects', 'curriculum', 'syllabus', 'syllabi'})

    matched_progs = forced_progs if forced_progs is not None else _find_matching_programs(question)
    if matched_progs.exists():
        sub_intent = _detect_sub_intent(question, prog_count=matched_progs.count())
        return _format_targeted_program_answer(matched_progs, sub_intent)

    matched_depts = forced_depts if forced_depts is not None else _find_matching_departments(question)
    if matched_depts.exists():
        depts = matched_depts.prefetch_related(
            Prefetch('programs', queryset=Program.objects.filter(is_active=True))
        )
        sub_intent = _detect_sub_intent(question)
        targeted = _format_targeted_dept_answer(depts, sub_intent)
        if targeted and not (tokens & {'course', 'courses', 'program', 'programs', 'fee', 'fees'}):
            return targeted

        lines = []
        for dept in depts:
            lines.append(f"{dept.name} ({dept.code}):")
            meta = _format_dept_meta(dept)
            if meta:
                lines.append(meta)
            contact = _format_dept_contact(dept)
            if contact:
                lines.append(contact)

            dept_progs = _filter_programs_by_degree(
                question,
                Program.objects.filter(department=dept, is_active=True).select_related('department'),
            )
            if dept_progs.exists():
                lines.append("Active Courses & Fees:")
                for prog in dept_progs:
                    lines.append(
                        _format_program_entry(
                            prog,
                            include_dept=False,
                            include_eligibility=True,
                            include_subjects=wants_subjects,
                        )
                    )
            else:
                lines.append("• No active courses are currently listed in this department.")
            lines.append("")
        return "\n".join(lines).strip()

    # Degree-level query without specific department/program (e.g. "UG courses", "PG courses", "MSc programs")
    all_progs = Program.objects.filter(is_active=True).select_related('department')
    degree_progs = _filter_programs_by_degree(question, all_progs)
    if degree_progs.exists() and degree_progs.count() != all_progs.count():
        lines = ["Matching Courses & Departments:"]
        for p in degree_progs[:15]:
            lines.append(
                _format_program_entry(
                    p,
                    include_dept=True,
                    include_eligibility=True,
                    include_subjects=wants_subjects,
                )
            )
        return "\n".join(lines)

    depts = Department.objects.filter(is_active=True).prefetch_related(
        Prefetch('programs', queryset=Program.objects.filter(is_active=True))
    )
    if not depts.exists():
        return "No active departments are currently listed."

    lines = ["Departments, Courses, Fees & Locations:"]
    for dept in depts:
        meta = _format_dept_meta(dept)
        header_line = f"• {dept.name} ({dept.code})"
        if meta:
            header_line += f" | {meta}"
        lines.append(header_line)
        contact = _format_dept_contact(dept)
        if contact:
            lines.append(f"  {contact}")
        active_progs = list(dept.programs.all())
        if active_progs:
            for prog in active_progs:
                lines.append(
                    f"  Course: {prog.name} ({prog.code}) – {prog.get_degree_type_display()} | "
                    f"Duration: {prog.duration} | Fee: {_format_fee(prog.fees)} | Intake: {prog.intake}"
                )
        else:
            lines.append("  Courses: No active courses listed yet.")
    return "\n".join(lines)


def _scholarships_info() -> str:
    today = timezone.localdate()
    scholarships = Scholarship.objects.filter(is_active=True).order_by('closing_date')
    if not scholarships.exists():
        return "There are no active scholarships listed at the moment."

    open_list = [s for s in scholarships if s.closing_date >= today]
    display_list = open_list if open_list else list(scholarships[:8])
    header = "Open Scholarships:" if open_list else "Active Scholarships:"

    lines = [header]
    for s in display_list[:10]:
        lines.append(
            f"• {s.name} – ₹{s.amount:,.2f} (Closes: {s.closing_date.strftime('%d %b %Y')})\n"
            f"  Eligibility: {_truncate(s.eligibility_criteria or 'Not specified', 110)}"
        )
    return "\n".join(lines)


def _fees_info(question: str = '', forced_progs=None, forced_depts=None) -> str:
    sections = []
    block = ContentBlock.objects.filter(topic='fees', is_published=True).first()
    if block:
        sections.append(block.body.strip())

    tokens = _tokenize(question)
    progs, matched_depts, _ = _resolve_programs_for_question(
        question, forced_progs=forced_progs, forced_depts=forced_depts,
    )

    budget = _extract_fee_budget(question)
    wants_lowest = bool(tokens & {'lowest', 'minimum', 'min', 'cheapest', 'sasta'}) or 'sabse kam' in _normalize_query(question)
    wants_highest = bool(tokens & {'highest', 'maximum', 'max', 'expensive', 'mehenga'}) or 'sabse zyada' in _normalize_query(question)

    if progs.exists():
        header = "Program Fee Structure:"
        if budget is not None:
            progs = progs.filter(fees__lte=budget).order_by('fees')
            header = f"Programs Within ₹{budget:,} Budget:"
        elif wants_lowest:
            progs = progs.order_by('fees')[:3]
            header = "Most Affordable Courses (Lowest Fees):"
        elif wants_highest:
            progs = progs.order_by('-fees')[:3]
            header = "Highest Fee Courses:"
        elif matched_depts.exists():
            dept_headers = ", ".join(
                f"{d.name} ({d.code})" + (f" – {d.location}" if d.location else "")
                for d in matched_depts
            )
            header = f"Fee Structure – {dept_headers}:"

        if progs:
            lines = [header]
            for p in progs[:15]:
                lines.append(
                    _format_program_entry(
                        p,
                        include_dept=True,
                        include_eligibility=False,
                        include_subjects=False,
                    )
                )
            sections.append("\n".join(lines))
        elif budget is not None:
            sections.append(f"No active courses found with tuition fees of ₹{budget:,} or less.")
    elif matched_depts.exists():
        dept_names = ", ".join(
            f"{d.name} ({d.code})" + (f" – {d.location}" if d.location else "")
            for d in matched_depts
        )
        sections.append(f"No active courses with fee structure are currently listed under {dept_names}.")

    if sections:
        return "\n\n".join(sections)
    return "Fee information is not currently available; please contact the university finance office."


def _calendar_info() -> str:
    today = timezone.localdate()
    published = AcademicCalendarEvent.objects.filter(is_published=True).order_by('start_date')
    if not published.exists():
        return "No academic calendar entries are currently published."

    upcoming = published.filter(end_date__gte=today)
    events = upcoming if upcoming.exists() else published.order_by('-start_date')[:10]
    header = "Upcoming Academic Calendar:" if upcoming.exists() else "Academic Calendar:"

    lines = [header]
    for ev in events[:12]:
        date_str = (
            ev.start_date.strftime('%d %b %Y')
            if ev.start_date == ev.end_date
            else f"{ev.start_date.strftime('%d %b %Y')} to {ev.end_date.strftime('%d %b %Y')}"
        )
        lines.append(f"• {ev.title} [{ev.event_type}] – {date_str}")
    return "\n".join(lines)


def _events_info() -> str:
    now = timezone.now()
    upcoming = (
        Event.objects.filter(status='Published', end_datetime__gte=now)
        .order_by('start_datetime')
    )
    if not upcoming.exists():
        return "There are no upcoming published events at the moment."

    lines = ["Upcoming Campus Events:"]
    for ev in upcoming[:10]:
        local_start = timezone.localtime(ev.start_datetime)
        start_str = local_start.strftime('%d %b %Y, %I:%M %p')
        venue = ev.venue or 'TBA'
        desc = _truncate(ev.description, 110)
        lines.append(f"• [{ev.category}] {ev.title}\n  When: {start_str} | Venue: {venue}\n  {desc}")
    return "\n".join(lines)


def _facilities_info() -> str:
    block = ContentBlock.objects.filter(topic='facilities', is_published=True).first()
    if block:
        return block.body.strip()

    dept_locations = list(
        Department.objects.filter(is_active=True)
        .exclude(location__isnull=True)
        .exclude(location__exact='')
        .values_list('name', 'location')[:6]
    )
    lines = [
        "CampusHub Facilities Overview:",
        "• Central Library & Digital Document Center",
        "• Computer & Departmental Research Laboratories",
        "• Student Hostels, Cafeteria & Medical Aid Center",
        "• Sports Complex & Wi-Fi Enabled Academic Campus",
    ]
    if dept_locations:
        lines.append("\nDepartment Blocks:")
        for name, loc in dept_locations:
            lines.append(f"• {name}: {loc}")
    return "\n".join(lines)


def _library_info() -> str:
    block = ContentBlock.objects.filter(topic='library', is_published=True).first()
    if block:
        return block.body.strip()

    doc_count = Document.objects.filter(is_published=True).count()
    lines = [
        "Central Library & Digital Resources:",
        "• Access textbooks, reference journals, e-resources, and quiet reading rooms.",
        "• University syllabi, forms, and circulars are also available in the Digital Document Center.",
    ]
    if doc_count:
        lines.append(f"• Currently {doc_count} published document(s) are available online in the Document Center.")
    return "\n".join(lines)


def _documents_info(question: str = '') -> str:
    docs = Document.objects.filter(is_published=True).order_by('-upload_date')
    if not docs.exists():
        matched_progs = _find_matching_programs(question)
        if matched_progs.exists():
            return _departments_info(question)
        return (
            "Digital Document Center:\n"
            "• No documents are currently published online. Check back later or visit Campus Info → Document Center."
        )

    tokens = [t for t in _tokenize(question) if len(t) > 2 and t not in {'document', 'documents', 'pdf', 'download', 'center', 'forms'}]
    if tokens:
        q_filter = Q()
        for t in tokens:
            q_filter |= Q(title__icontains=t) | Q(category__icontains=t) | Q(description__icontains=t)
        filtered = docs.filter(q_filter)
        if filtered.exists():
            docs = filtered

    lines = ["Published University Documents:"]
    for doc in docs[:10]:
        size = f" ({doc.file_size})" if doc.file_size else ""
        lines.append(f"• [{doc.category}] {doc.title}{size}")
    return "\n".join(lines)


def _faculty_info(question: str = '') -> str:
    matched_depts = _find_matching_departments(question)
    matched_faculty = _find_matching_faculty(question)
    if matched_faculty.exists():
        faculties = matched_faculty
        header = "Matching Faculty Members:"
    else:
        qs = FacultyProfile.objects.filter(is_active=True).select_related('user', 'department')
        if matched_depts.exists():
            faculties = qs.filter(department__in=matched_depts)
            header = "Department Faculty Members:"
        else:
            faculties = qs
            header = "Faculty Directory:"

    total = faculties.count()
    if total == 0:
        return "No matching active faculty records were found."

    lines = [header]
    if matched_depts.exists():
        for dept in matched_depts:
            meta = _format_dept_meta(dept)
            if meta:
                lines.append(f"{dept.name} ({dept.code}) – {meta}")
    for f in faculties[:12]:
        dept = f.department.name if f.department else 'General'
        spec = f" | {f.specialization}" if f.specialization else ""
        full_name = f.user.get_full_name() or f.user.username
        lines.append(f"• {full_name} – {f.designation} ({dept}){spec}")
    if total > 12:
        lines.append(f"\nShowing 12 of {total} active faculty members. Ask with a department or professor name to narrow down.")
    return "\n".join(lines)


def _rules_info() -> str:
    sections = []
    block = ContentBlock.objects.filter(topic='rules', is_published=True).first()
    if block:
        sections.append(block.body.strip())

    reg_docs = Document.objects.filter(
        is_published=True,
        category__in=['Academic Regulations', 'Examination Guidelines', 'Official Circulars'],
    )[:5]
    if reg_docs.exists():
        doc_lines = ["Published Policy Documents:"]
        for d in reg_docs:
            doc_lines.append(f"• {d.title} ({d.category})")
        sections.append("\n".join(doc_lines))

    if sections:
        return "\n\n".join(sections)

    return (
        "University Rules & Regulations:\n"
        "• Maintain minimum required attendance as per academic regulations.\n"
        "• Carry your university ID card on campus and during examinations.\n"
        "• Follow academic integrity guidelines and campus code of conduct.\n"
        "• Check Campus Info → Document Center for official circulars and regulation PDFs."
    )


def _career_info(question: str = '', forced_progs=None, forced_depts=None) -> str:
    today = timezone.localdate()
    matched_progs = forced_progs if forced_progs is not None else _find_matching_programs(question)
    matched_depts = forced_depts if forced_depts is not None else _find_matching_departments(question)
    if not matched_depts.exists() and matched_progs.exists():
        dept_ids = list(matched_progs.values_list('department_id', flat=True))
        matched_depts = Department.objects.filter(id__in=dept_ids, is_active=True)

    sections = []
    if matched_progs.exists():
        prog_lines = ["Program Career Scope:"]
        for p in matched_progs[:4]:
            scope = p.career_opportunities or p.description
            prog_lines.append(f"• {p.name} ({p.code}) – {p.department.name}\n  {_truncate(scope, 160)}")
        sections.append("\n".join(prog_lines))

    base_qs = Opportunity.objects.filter(status='Published').select_related('company', 'department')
    if matched_depts.exists():
        base_qs = base_qs.filter(Q(department__in=matched_depts) | Q(department__isnull=True))

    open_qs = base_qs.filter(deadline__gte=today).order_by('deadline')
    opps = open_qs if open_qs.exists() else base_qs.order_by('-deadline')

    if opps.exists():
        header = "Open Placement & Internship Opportunities:" if open_qs.exists() else "Recent Placement Opportunities:"
        lines = [header]
        for opp in opps[:10]:
            salary = f" | Compensation: {opp.salary}" if opp.salary else ""
            lines.append(
                f"• {opp.title} at {opp.company.name} ({opp.opportunity_type}, {opp.work_mode})\n"
                f"  Location: {opp.work_location}{salary} | Deadline: {opp.deadline.strftime('%d %b %Y')}"
            )
        sections.append("\n".join(lines))

    if sections:
        return "\n\n".join(sections)
    return "There are no published placement opportunities at this time."


def _exams_info(question: str = '', forced_progs=None, forced_depts=None) -> str:
    progs, _, is_filtered = _resolve_programs_for_question(
        question, forced_progs=forced_progs, forced_depts=forced_depts,
    )
    qs = Examination.objects.select_related('program', 'program__department').order_by('start_date')
    if is_filtered and progs.exists():
        qs = qs.filter(program__in=progs)

    upcoming = qs.filter(status__in=['Upcoming', 'Ongoing'])
    display = upcoming if upcoming.exists() else qs.order_by('-start_date')[:10]
    if not display.exists():
        return "No examination schedules are currently published. Check My Portal for personal exam details."

    header = "Upcoming & Ongoing University Examinations:" if upcoming.exists() else "Recent University Examinations:"
    lines = [header]
    for ex in display[:12]:
        date_str = f"{ex.start_date.strftime('%d %b %Y')} to {ex.end_date.strftime('%d %b %Y')}"
        lines.append(
            f"• {ex.name} ({ex.program.code}, Sem {ex.semester}) – [{ex.status}]\n"
            f"  Dates: {date_str} | Type: {ex.examination_type}"
        )
    return "\n".join(lines)


def _about_info() -> str:
    dept_count = Department.objects.filter(is_active=True).count()
    prog_count = Program.objects.filter(is_active=True).count()
    fac_count = FacultyProfile.objects.filter(is_active=True).count()
    sch_count = Scholarship.objects.filter(is_active=True).count()
    dept_list = ", ".join(
        f"{d.name} ({d.code})" for d in Department.objects.filter(is_active=True)[:8]
    )
    return (
        "About CampusHub University Portal:\n"
        "• CampusHub is an integrated smart university platform connecting admissions, academics, departments, placements, and student services.\n"
        f"• Active Academic Units: {dept_count} Departments, {prog_count} Degree Programs, {fac_count} Active Faculty Members, and {sch_count} Scholarships.\n"
        + (f"• Departments: {dept_list}\n" if dept_list else "")
        + "• Campus Address: CampusHub Tower, Academic Boulevard, Knowledge Park, Cyber City 380001\n"
        "• Office Hours: Monday – Friday, 8:30 AM – 5:30 PM"
    )


def _news_info() -> str:
    today = timezone.localdate()
    notices = (
        Notice.objects.filter(is_published=True)
        .filter(Q(expiry_date__isnull=True) | Q(expiry_date__gte=today))
        .order_by('-publication_date', '-created_at')[:6]
    )
    sections = []
    if notices.exists():
        lines = ["Latest University Notices & Announcements:"]
        for n in notices:
            priority_tag = f" [{n.priority}]" if n.priority in ('High', 'Urgent') else ""
            lines.append(
                f"• [{n.category}]{priority_tag} {n.title} ({n.publication_date.strftime('%d %b %Y')})\n"
                f"  {_truncate(n.description, 100)}"
            )
        sections.append("\n".join(lines))

    block = ContentBlock.objects.filter(topic='news', is_published=True).first()
    if block:
        sections.append(block.body.strip())

    if sections:
        return "\n\n".join(sections)
    return "No active university news or notices are currently available."


def _contact_info(question: str = '', forced_progs=None, forced_depts=None) -> str:
    matched_depts = forced_depts if forced_depts is not None else _find_matching_departments(question)
    if not matched_depts.exists():
        matched_progs = forced_progs if forced_progs is not None else _find_matching_programs(question)
        if matched_progs.exists():
            dept_ids = list(matched_progs.values_list('department_id', flat=True))
            matched_depts = Department.objects.filter(id__in=dept_ids, is_active=True)

    if matched_depts.exists():
        lines = ["Department Contact Details:"]
        for dept in matched_depts:
            meta = _format_dept_meta(dept)
            contact = _format_dept_contact(dept)
            lines.append(
                f"• {dept.name} ({dept.code})\n"
                + (f"  {meta}\n" if meta else "")
                + (f"  {contact}" if contact else "  Contact: Please reach out via support@campushub-portal.edu")
            )
        return "\n".join(lines)

    lines = [
        "CampusHub Support & Contact:",
        "• Email: support@campushub-portal.edu",
        "• Helpline: +1 (800) 555-CAMPUS / +1 (800) 555-2267",
        "• Address: CampusHub Tower, Academic Boulevard, Knowledge Park, Cyber City 380001",
        "• Office Hours: Monday – Friday, 8:30 AM – 5:30 PM",
        "• Use the Contact page on the portal to send a message to university administration.",
    ]
    dept_contacts = list(
        Department.objects.filter(is_active=True)
        .exclude(email__isnull=True)
        .exclude(email__exact='')
        .values_list('name', 'email', 'phone')[:6]
    )
    if dept_contacts:
        lines.append("\nDepartment Helpdesks:")
        for name, email, phone in dept_contacts:
            phone_str = f" | {phone}" if phone else ""
            lines.append(f"• {name}: {email}{phone_str}")
    return "\n".join(lines)


def _log_unanswered_query(question: str):
    normalized = ' '.join(question.split())[:500]
    if not normalized:
        return
    try:
        obj, created = UnansweredQuery.objects.get_or_create(question=normalized)
        if not created:
            UnansweredQuery.objects.filter(pk=obj.pk).update(
                hit_count=F('hit_count') + 1,
                last_asked_at=timezone.now(),
            )
    except Exception:
        pass


def _build_dynamic_suggestions(topic: str, matched_progs, matched_depts) -> list:
    if matched_progs is not None and matched_progs.count() == 1:
        prog = matched_progs.first()
        return [
            f"{prog.code} fee & duration",
            f"{prog.code} eligibility",
            f"{prog.code} subjects",
            f"Apply for {prog.code}",
        ]
    if matched_depts is not None and matched_depts.count() == 1:
        dept = matched_depts.first()
        return [
            f"{dept.code} fees",
            f"{dept.code} faculty",
            f"{dept.code} location & HOD",
            "Admissions",
        ]
    return TOPIC_SUGGESTIONS.get(topic, [])


def get_assistant_response(question: str, user=None, context: dict = None) -> dict:
    """Resolve a campus-related question into structured answer, topic, suggestions, and links."""
    q = _normalize_query(question)
    tokens = _tokenize(question)

    if _is_personal_portal_query(q, tokens):
        return {
            'answer': (
                "For personal academic records (such as your attendance, exam results, marks, or timetable), "
                "please check My Portal from the main navigation bar."
            ),
            'topic': 'other',
            'suggestions': TOPIC_SUGGESTIONS['other'],
            'links': [],
        }

    faq, faq_score = _find_matching_faq(question)
    topic = detect_topic(question)

    # Admin-managed FAQ overrides fallback or serves high-confidence custom matches
    if faq and (topic == 'other' or faq_score >= 6):
        return {
            'answer': f"{faq.title}:\n{faq.answer}",
            'topic': 'faq',
            'suggestions': TOPIC_SUGGESTIONS['faq'],
            'links': _topic_links('contact'),
        }

    # Resolve explicit entities or conversational follow-up context
    matched_progs = _find_matching_programs(question)
    matched_depts = _find_matching_departments(question)
    forced_progs = None
    forced_depts = None

    if not matched_progs.exists() and not matched_depts.exists() and context and _is_followup_question(question, tokens):
        ctx_prog_ids = context.get('program_ids') or []
        ctx_dept_ids = context.get('dept_ids') or []
        if ctx_prog_ids:
            forced_progs = Program.objects.filter(id__in=ctx_prog_ids, is_active=True).select_related('department')
            matched_progs = forced_progs
        elif ctx_dept_ids:
            forced_depts = Department.objects.filter(id__in=ctx_dept_ids, is_active=True)
            matched_depts = forced_depts
        if topic == 'other' and (matched_progs.exists() or matched_depts.exists()):
            topic = 'departments'

    handlers = {
        'greetings': _greetings_info,
        'thanks': _thanks_info,
        'help': _help_info,
        'admissions': lambda: _admissions_info(question, forced_progs=forced_progs, forced_depts=forced_depts),
        'departments': lambda: _departments_info(question, forced_progs=forced_progs, forced_depts=forced_depts),
        'scholarships': _scholarships_info,
        'fees': lambda: _fees_info(question, forced_progs=forced_progs, forced_depts=forced_depts),
        'calendar': _calendar_info,
        'events': _events_info,
        'facilities': _facilities_info,
        'library': _library_info,
        'documents': lambda: _documents_info(question),
        'faculty': lambda: _faculty_info(question),
        'rules': _rules_info,
        'career': lambda: _career_info(question, forced_progs=forced_progs, forced_depts=forced_depts),
        'exams': lambda: _exams_info(question, forced_progs=forced_progs, forced_depts=forced_depts),
        'about': _about_info,
        'news': _news_info,
        'contact': lambda: _contact_info(question, forced_progs=forced_progs, forced_depts=forced_depts),
    }

    handler = handlers.get(topic)
    if handler:
        if isinstance(context, dict):
            if matched_progs.exists() and matched_progs.count() <= 3:
                context['program_ids'] = list(matched_progs.values_list('id', flat=True))
                context['dept_ids'] = list(matched_progs.values_list('department_id', flat=True).distinct())
            elif matched_depts.exists() and matched_depts.count() <= 2:
                context['program_ids'] = []
                context['dept_ids'] = list(matched_depts.values_list('id', flat=True))
            context['topic'] = topic

        return {
            'answer': handler(),
            'topic': topic,
            'suggestions': _build_dynamic_suggestions(topic, matched_progs, matched_depts),
            'links': _topic_links(topic),
        }

    _log_unanswered_query(question)
    fallback = (
        "I can help with general CampusHub information! Try asking about:\n"
        "• Admissions, Eligibility, Departments, Courses, or Fee Structure\n"
        "• Scholarships, Academic Calendar, Exam Schedule, or Upcoming Events\n"
        "• Campus Facilities, Library, Document Center, or Rules\n"
        "• Faculty Directory, Placements, Latest Notices, or Contact Info\n\n"
        "For personal academic details (like attendance, exam results, or timetable), please check My Portal."
    )
    return {
        'answer': fallback,
        'topic': 'other',
        'suggestions': TOPIC_SUGGESTIONS['other'],
        'links': [],
    }
