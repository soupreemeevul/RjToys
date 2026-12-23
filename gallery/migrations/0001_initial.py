from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Figure',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=100)),
                ('caption', models.TextField(blank=True, max_length=1200)),
                ('alt_text', models.CharField(blank=True, max_length=250)),
                ('section', models.CharField(choices=[('workbench', 'On the workbench'), ('completed', 'Completed customs')], default='workbench', max_length=12)),
                ('published', models.BooleanField(default=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('image_name', models.CharField(editable=False, max_length=80, unique=True)),
                ('jpeg', models.BinaryField()),
                ('width', models.PositiveIntegerField(editable=False)),
                ('height', models.PositiveIntegerField(editable=False)),
            ],
            options={
                'ordering': ['-updated_at', '-pk'],
            },
        ),
    ]
