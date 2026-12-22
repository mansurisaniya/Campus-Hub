from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('admissions', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='admission',
            name='name',
            field=models.CharField(max_length=200, blank=True, null=True),
        ),
    ]
