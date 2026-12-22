# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations


def update_demo_faculty_names(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    FacultyProfile = apps.get_model('accounts', 'FacultyProfile')
    # Mapping of employee_id to new (first_name, last_name)
    name_map = {
        'EMP0002': ('Neha', 'Shah'),
        'EMP0003': ('Amit', 'Patel'),
        'EMP0004': ('Meera', 'Joshi'),
        'EMP0005': ('Karan', 'Desai'),
    }
    for emp_id, (first, last) in name_map.items():
        try:
            faculty = FacultyProfile.objects.get(employee_id=emp_id)
            user = faculty.user
            user.first_name = first
            user.last_name = last
            user.save()
        except FacultyProfile.DoesNotExist:
            # If the faculty profile does not exist, skip silently
            continue


def noop_reverse(apps, schema_editor):
    # No reverse operation; names are data changes
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0003_alter_facultyprofile_options_and_more'),
    ]
    operations = [
        migrations.RunPython(update_demo_faculty_names, reverse_code=noop_reverse),
    ]
