# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import random, string
# from django.contrib.auth import get_user_model  # Not needed in migration


def cleanup_and_add_engineering(apps, schema_editor):
    Department = apps.get_model('departments', 'Department')
    Program = apps.get_model('academics', 'Program')
    FacultyProfile = apps.get_model('accounts', 'FacultyProfile')
    StudentProfile = apps.get_model('accounts', 'StudentProfile')
    User = apps.get_model('auth', 'User')
    try:
        Opportunity = apps.get_model('placements', 'Opportunity')
    except LookupError:
        Opportunity = None

    # Identify placeholder departments (name starts with 'Department')
    placeholders = Department.objects.filter(name__startswith='Department')

    # Preserve related faculty, student, and placement records by nullifying department foreign keys
    FacultyProfile.objects.filter(department__in=placeholders).update(department=None)
    StudentProfile.objects.filter(department__in=placeholders).update(department=None)
    if Opportunity:
        Opportunity.objects.filter(department__in=placeholders).update(department=None)

    # Delete programs that belong to placeholder departments (assumed dummy)
    Program.objects.filter(department__in=placeholders).delete()

    # Finally delete placeholder departments
    placeholders.delete()

    # Create School of Engineering if it does not exist
    engineering, created = Department.objects.get_or_create(
        code='SOE',
        defaults={
            'name': 'School of Engineering',
            'description': (
                'Offers engineering education with a focus on practical learning, '
                'technical skills, innovation, and industry-oriented projects.'
            ),
            'location': 'Engineering Block',
            'established_year': 2020,
        },
    )

    # Helper to generate unique usernames
    def random_username(base):
        suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=5))
        return f"{base}_{suffix}"

    # List of genuine department names (including the newly created engineering)
    genuine_names = [
        'School of Arts',
        'School of Commerce',
        'School of Computer Science',
        'School of Management',
        'School of Science',
        'School of Engineering',
    ]
    genuine_departments = Department.objects.filter(name__in=genuine_names)

    for dept in genuine_departments:
        for idx in range(1, 3):
            employee_id = f"{dept.code}-{idx:03d}"
            if FacultyProfile.objects.filter(employee_id=employee_id).exists():
                continue  # already created
            # Create linked user with unusable password (cannot log in)
            username = random_username(dept.code.lower())
            user = User.objects.create(username=username, password='')
            # Create demo faculty profile
            FacultyProfile.objects.create(
                user=user,
                employee_id=employee_id,
                department=dept,
                designation='Assistant Professor',
                qualification='Ph.D. in ' + dept.name.split()[-1],
                specialization='Specialist in ' + dept.name.split()[-1],
                experience=5,
            )

class Migration(migrations.Migration):
    dependencies = [
        ('departments', '0001_initial'),
        ('accounts', '0001_initial'),
        ('academics', '0001_initial'),

    ]
    operations = [
        migrations.RunPython(cleanup_and_add_engineering, reverse_code=migrations.RunPython.noop),
    ]
