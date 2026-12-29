import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import apps.common.ids


def backfill_organisations(apps, schema_editor):
    Organisation = apps.get_model("buildings", "Organisation")
    Building = apps.get_model("buildings", "Building")
    org = Organisation.objects.filter(name="Default Organisation").first()
    if org is None:
        org = Organisation.objects.create(name="Default Organisation", is_active=True)
    Building.objects.filter(organisation_id__isnull=True).update(organisation_id=org.id)


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("buildings", "0002_accesspolicy_max_visitor_stay_days"),
    ]

    operations = [
        migrations.CreateModel(
            name="Organisation",
            fields=[
                (
                    "id",
                    models.CharField(
                        default=apps.common.ids.generate_cuid,
                        editable=False,
                        max_length=36,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("name", models.CharField(max_length=120)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "organisations",
                "ordering": ["name"],
            },
        ),
        migrations.AddField(
            model_name="building",
            name="organisation",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="buildings",
                to="buildings.organisation",
            ),
        ),
        migrations.RunPython(backfill_organisations, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="building",
            name="organisation",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="buildings",
                to="buildings.organisation",
            ),
        ),
        migrations.AddIndex(
            model_name="building",
            index=models.Index(fields=["organisation"], name="buildings_organis_6f0e2a_idx"),
        ),
        migrations.CreateModel(
            name="BuildingManager",
            fields=[
                (
                    "id",
                    models.CharField(
                        default=apps.common.ids.generate_cuid,
                        editable=False,
                        max_length=36,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "building",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="managers",
                        to="buildings.building",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="building_managers",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "building_managers",
            },
        ),
        migrations.AddIndex(
            model_name="buildingmanager",
            index=models.Index(fields=["building"], name="building_ma_buildin_8c1a11_idx"),
        ),
        migrations.AddIndex(
            model_name="buildingmanager",
            index=models.Index(fields=["user"], name="building_ma_user_id_9d2b22_idx"),
        ),
        migrations.AddConstraint(
            model_name="buildingmanager",
            constraint=models.UniqueConstraint(
                fields=("building", "user"),
                name="unique_building_manager",
            ),
        ),
    ]
