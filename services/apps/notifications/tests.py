from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.access.codes import code_lookup_hash, hash_access_code
from apps.access.models import (
    AccessCredential,
    Invitation,
    InvitationStatus,
    InvitationType,
    Visitor,
)
from apps.accounts.models import Role, User
from apps.buildings.models import (
    AccessPolicy,
    Building,
    BuildingResident,
    BuildingSecurity,
    Organisation,
)
from apps.notifications.models import Notification


@pytest.fixture
def notify_world(db):
    org = Organisation.objects.create(name="Notify Org")
    building = Building.objects.create(organisation=org, name="Notify Bldg", address="9 Alert St")
    AccessPolicy.objects.create(building=building)
    resident = User.objects.create_user(
        email="res-notify@test.local",
        password="Password123!",
        full_name="Notify Resident",
        role=Role.RESIDENT,
    )
    BuildingResident.objects.create(building=building, user=resident, unit_number="2B")
    security = User.objects.create_user(
        email="sec-notify@test.local",
        password="Password123!",
        full_name="Notify Security",
        role=Role.SECURITY,
    )
    BuildingSecurity.objects.create(building=building, user=security)
    return {"building": building, "resident": resident, "security": security}


@pytest.mark.django_db
def test_entry_creates_guest_arrived_notification(notify_world):
    now = timezone.now()
    visitor = Visitor.objects.create(full_name="Arriving Guest", phone="+27821234567")
    invitation = Invitation.objects.create(
        building=notify_world["building"],
        resident=notify_world["resident"],
        visitor=visitor,
        invitation_type=InvitationType.RESIDENT_VISITOR,
        status=InvitationStatus.ACTIVE,
        valid_from=now - timedelta(hours=1),
        expires_at=now + timedelta(hours=6),
    )
    code = "654321"
    AccessCredential.objects.create(
        invitation=invitation,
        code_hash=hash_access_code(code),
        code_lookup=code_lookup_hash(code),
    )
    client = APIClient()
    client.force_authenticate(user=notify_world["security"])
    response = client.post("/api/v1/security/codes/entry/", {"code": code}, format="multipart")
    assert response.status_code == 201

    notes = list(Notification.objects.filter(user=notify_world["resident"]))
    assert len(notes) == 1
    assert notes[0].type == "GUEST_ARRIVED"
    assert "Arriving Guest" in notes[0].body

    resident_client = APIClient()
    resident_client.force_authenticate(user=notify_world["resident"])
    listed = resident_client.get("/api/v1/notifications/")
    assert listed.status_code == 200
    assert len(listed.data) == 1

    mark = resident_client.post(f"/api/v1/notifications/{notes[0].id}/read/", {}, format="json")
    assert mark.status_code == 200
    assert mark.data["read_at"] is not None
