from django.db import migrations, models


def create_default_admin(apps, schema_editor):
    AdminCredential = apps.get_model('syncflexApp', 'AdminCredential')
    if not AdminCredential.objects.filter(username='admin').exists():
        AdminCredential.objects.create(username='admin', password='admin123', is_active=True)


class Migration(migrations.Migration):
    dependencies = [
        ('syncflexApp', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='AdminCredential',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('username', models.CharField(max_length=100, unique=True)),
                ('password', models.CharField(max_length=255)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'db_table': 'admin_credentials'},
        ),
        migrations.RunPython(create_default_admin, migrations.RunPython.noop),
    ]
