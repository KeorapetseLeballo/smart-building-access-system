import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("buildings", "0003_organisation_building_manager"),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[
                    ("PLATFORM_SUPER_ADMIN", "Platform super admin"),
                    ("ADMIN", "Organisation administrator"),
                    ("BUILDING_MANAGER", "Building manager"),
                    ("RESIDENT", "Resident"),
                    ("SECURITY", "Security"),
                ],
                db_index=True,
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="user",
            name="organisation",
            field=models.ForeignKey(
                blank=True,
                help_text="Required for organisation admins; optional context for others.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="users",
                to="buildings.organisation",
            ),
        ),
    ]
