from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.access.codes import code_lookup_hash, hash_access_code
from apps.access.models import (
    AccessCredential,
    AccessEvent,
    AccessEventType,
    Invitation,
    InvitationStatus,
    InvitationType,
    Visitor,
)
from apps.access.security_services import get_security_metrics, record_entry
from apps.accounts.models import Role, User
from apps.buildings.models import (
    AccessPolicy,
    Building,
    BuildingResident,
    BuildingSecurity,
    Organisation,
)
from apps.common.exceptions import GatePassError


@pytest.fixture
def world(db):
    org = Organisation.objects.create(name="Test Org")
    building_a = Building.objects.create(organisation=org, name="Building A", address="1 A Street")
    AccessPolicy.objects.create(building=building_a)
    building_b = Building.objects.create(organisation=org, name="Building B", address="2 B Street")
    AccessPolicy.objects.create(building=building_b)

    resident = User.objects.create_user(
        email="res@test.local",
        password="Password123!",
        full_name="Resident Test",
        role=Role.RESIDENT,
    )
    BuildingResident.objects.create(building=building_a, user=resident, unit_number="101")

    security_a = User.objects.create_user(
        email="sec-a@test.local",
        password="Password123!",
        full_name="Security A",
        role=Role.SECURITY,
    )
    BuildingSecurity.objects.create(building=building_a, user=security_a)

    security_b = User.objects.create_user(
        email="sec-b@test.local",
        password="Password123!",
        full_name="Security B",
        role=Role.SECURITY,
    )
    BuildingSecurity.objects.create(building=building_b, user=security_b)

    return {
        "building_a": building_a,
        "building_b": building_b,
        "resident": resident,
        "security_a": security_a,
        "security_b": security_b,
    }


def _make_invitation(building, resident, code="123456", status=InvitationStatus.ACTIVE):
    now = timezone.now()
    visitor = Visitor.objects.create(full_name="Guest Visitor", phone="+27821234567")
    invitation = Invitation.objects.create(
        building=building,
        resident=resident,
        visitor=visitor,
        invitation_type=InvitationType.RESIDENT_VISITOR,
        status=status,
        valid_from=now - timedelta(hours=1),
        expires_at=now + timedelta(hours=6),
    )
    AccessCredential.objects.create(
        invitation=invitation,
        code_hash=hash_access_code(code),
        code_lookup=code_lookup_hash(code),
    )
    return invitation, code


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_lookup_success(world):
    invitation, code = _make_invitation(world["building_a"], world["resident"])
    client = _auth_client(world["security_a"])
    response = client.post("/api/v1/security/codes/lookup/", {"code": code}, format="json")
    assert response.status_code == 200
    assert response.data["invitation_id"] == invitation.id
    assert response.data["can_enter"] is True
    assert response.data["already_inside"] is False


@pytest.mark.django_db
def test_lookup_wrong_building_uniform_401(world):
    _invitation, code = _make_invitation(world["building_a"], world["resident"])
    client = _auth_client(world["security_b"])
    response = client.post("/api/v1/security/codes/lookup/", {"code": code}, format="json")
    assert response.status_code == 401
    assert response.data["error"] == "Invalid or expired access code"


@pytest.mark.django_db
def test_entry_and_exit_by_code_flow(world):
    invitation, code = _make_invitation(world["building_a"], world["resident"])
    client = _auth_client(world["security_a"])

    entry = client.post("/api/v1/security/codes/entry/", {"code": code}, format="multipart")
    assert entry.status_code == 201
    invitation.refresh_from_db()
    assert invitation.status == InvitationStatus.ENTERED
    assert AccessEvent.objects.filter(invitation=invitation, event_type="ENTRY").exists()
    assert entry.data["can_exit"] is True

    id_exit = client.post(f"/api/v1/security/invitations/{invitation.id}/exit/", {}, format="json")
    assert id_exit.status_code == 400

    exit_resp = client.post("/api/v1/security/codes/exit/", {"code": code}, format="json")
    assert exit_resp.status_code == 200
    invitation.refresh_from_db()
    assert invitation.status == InvitationStatus.COMPLETED
    assert AccessEvent.objects.filter(invitation=invitation, event_type="EXIT").exists()


@pytest.mark.django_db
def test_overdue_blocks_code_exit_allows_id_exit(world):
    invitation, code = _make_invitation(world["building_a"], world["resident"])
    client = _auth_client(world["security_a"])
    entry = client.post("/api/v1/security/codes/entry/", {"code": code}, format="multipart")
    assert entry.status_code == 201

    invitation.expires_at = timezone.now() - timedelta(minutes=1)
    invitation.save(update_fields=["expires_at", "updated_at"])

    lookup = client.post("/api/v1/security/codes/lookup/", {"code": code}, format="json")
    assert lookup.status_code == 200
    assert lookup.data["can_exit"] is False
    assert lookup.data["is_overdue"] is True

    code_exit = client.post("/api/v1/security/codes/exit/", {"code": code}, format="json")
    assert code_exit.status_code == 400

    id_exit = client.post(f"/api/v1/security/invitations/{invitation.id}/exit/", {}, format="json")
    assert id_exit.status_code == 200
    invitation.refresh_from_db()
    assert invitation.status == InvitationStatus.COMPLETED


@pytest.mark.django_db
def test_concurrent_redeem_second_fails(world):
    _invitation, code = _make_invitation(world["building_a"], world["resident"])
    record_entry(world["security_a"], code)
    with pytest.raises(GatePassError) as exc:
        record_entry(world["security_a"], code)
    assert exc.value.status == 409


@pytest.mark.django_db
def test_no_early_entry_before_valid_from(world):
    now = timezone.now()
    visitor = Visitor.objects.create(full_name="Early Guest")
    invitation = Invitation.objects.create(
        building=world["building_a"],
        resident=world["resident"],
        visitor=visitor,
        invitation_type=InvitationType.RESIDENT_VISITOR,
        status=InvitationStatus.PENDING,
        valid_from=now + timedelta(days=1),
        expires_at=now + timedelta(days=2),
    )
    code = "999999"
    AccessCredential.objects.create(
        invitation=invitation,
        code_hash=hash_access_code(code),
        code_lookup=code_lookup_hash(code),
    )
    client = _auth_client(world["security_a"])
    response = client.post("/api/v1/security/codes/lookup/", {"code": code}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_security_metrics_use_south_african_day_boundary(world):
    invitation, _code = _make_invitation(
        world["building_a"], world["resident"], status=InvitationStatus.ENTERED
    )
    event = AccessEvent.objects.create(
        invitation=invitation,
        visitor=invitation.visitor,
        security_user=world["security_a"],
        event_type=AccessEventType.ENTRY,
    )
    # 23:30 SAST on 27 Dec is still the previous South African day,
    # but already 21:30 UTC on 27 Dec — UTC-day metrics would count it on 28 Dec 01:00 SAST.
    AccessEvent.objects.filter(id=event.id).update(
        event_timestamp=datetime(2026, 12, 27, 21, 30, tzinfo=UTC)
    )
    frozen_now = datetime(2026, 12, 27, 23, 0, tzinfo=UTC)  # 01:00 SAST on 28 Dec

    with patch("apps.access.security_services.dj_timezone.now", return_value=frozen_now):
        metrics = get_security_metrics(world["security_a"])

    assert metrics["entries_today"] == 0
