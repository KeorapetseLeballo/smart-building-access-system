from django.db import transaction

from apps.accounts.permissions import is_platform_super_admin
from apps.audit.services import write_audit_log
from apps.buildings.models import Organisation
from apps.common.exceptions import GatePassError


def list_organisations(actor):
    if not is_platform_super_admin(actor):
        raise GatePassError("Only platform super admins can list organisations", 403)
    return Organisation.objects.all().order_by("name")


@transaction.atomic
def create_organisation(data: dict, actor) -> Organisation:
    if not is_platform_super_admin(actor):
        raise GatePassError("Only platform super admins can create organisations", 403)
    org = Organisation.objects.create(
        name=data["name"].strip(),
        is_active=data.get("is_active", True),
    )
    write_audit_log(
        actor_user_id=actor.id,
        action="ORGANISATION_CREATED",
        entity_type="Organisation",
        entity_id=org.id,
        metadata={"name": org.name},
    )
    return org
