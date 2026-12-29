from django.db import migrations


def link_admins_to_building_organisations(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    Building = apps.get_model("buildings", "Building")

    org_ids = list(
        dict.fromkeys(
            Building.objects.exclude(organisation_id=None).values_list("organisation_id", flat=True)
        )
    )
    if not org_ids:
        return

    if len(org_ids) == 1:
        target_org_id = org_ids[0]
    else:
        counts: dict[str, int] = {}
        for organisation_id in Building.objects.exclude(organisation_id=None).values_list(
            "organisation_id", flat=True
        ):
            counts[organisation_id] = counts.get(organisation_id, 0) + 1
        target_org_id = max(counts, key=counts.get)

    User.objects.filter(role="ADMIN", organisation_id__isnull=True).update(
        organisation_id=target_org_id
    )


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_user_organisation_role_expand"),
        ("buildings", "0003_organisation_building_manager"),
    ]

    operations = [
        migrations.RunPython(
            link_admins_to_building_organisations,
            migrations.RunPython.noop,
        ),
    ]
