# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations


def clear_posters(apps, schema_editor):
    Event = apps.get_model('events', 'Event')
    for event in Event.objects.all():
        if event.poster:
            event.poster.delete(save=False)
            event.poster = None
            event.save(update_fields=['poster'])

class Migration(migrations.Migration):
    dependencies = [
        ('events', '0002_eventregistration'),
    ]

    operations = [
        migrations.RunPython(clear_posters, reverse_code=migrations.RunPython.noop),
    ]
