from django.db import migrations, models
from django.utils import timezone

def create_sample_scholarships(apps, schema_editor):
    Scholarship = apps.get_model('academics', 'Scholarship')
    today = timezone.now().date()
    samples = [
        {
            'name': 'Merit Scholarship',
            'description': 'Awarded to top 10% of students.',
            'eligibility_criteria': 'GPA >= 3.7',
            'amount': 5000.00,
            'opening_date': today,
            'closing_date': today.replace(year=today.year + 1),
            'required_documents': 'Transcript, ID proof',
            'is_active': True,
        },
        {
            'name': 'Need Based Scholarship',
            'description': 'Support for financially challenged students.',
            'eligibility_criteria': 'Family income < $30,000',
            'amount': 3000.00,
            'opening_date': today,
            'closing_date': today.replace(year=today.year + 1),
            'required_documents': 'Income certificate, ID proof',
            'is_active': True,
        },
        {
            'name': 'Sports Excellence Scholarship',
            'description': 'For outstanding athletes.',
            'eligibility_criteria': 'National level representation',
            'amount': 4000.00,
            'opening_date': today,
            'closing_date': today.replace(year=today.year + 1),
            'required_documents': 'Sports certificate, ID proof',
            'is_active': False,
        },
    ]
    for data in samples:
        Scholarship.objects.update_or_create(name=data['name'], defaults=data)

def remove_sample_scholarships(apps, schema_editor):
    Scholarship = apps.get_model('academics', 'Scholarship')
    Scholarship.objects.filter(name__in=['Merit Scholarship', 'Need Based Scholarship', 'Sports Excellence Scholarship']).delete()

class Migration(migrations.Migration):
    dependencies = [
        ('academics', '0004_scholarship'),
    ]
    operations = [
        migrations.RunPython(create_sample_scholarships, reverse_code=remove_sample_scholarships),
    ]
