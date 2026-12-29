from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.access.models import Invitation
from apps.accounts.models import Role, User
from apps.buildings.models import AccessPolicy, Building, BuildingResident, Organisation

VISIT_TZ = ZoneInfo("Africa/Johannesburg")


@pytest.fixture
def resident_world(db):
    org = Organisation.objects.create(name="Invite Org")
    building = Building.objects.create(organisation=org, name="Tower", address="1 Main")
    AccessPolicy.objects.create(building=building, max_visitor_stay_days=7)
    resident = User.objects.create_user(
        email="res-invite@test.local",
        password="Password123!",
        full_name="Resident",
        role=Role.RESIDENT,
    )
    BuildingResident.objects.create(building=building, user=resident, unit_number="1A")
    return {"building": building, "resident": resident}


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_create_visitor_multi_day_and_phone(resident_world):
    client = _client(resident_world["resident"])
    start = timezone.now().astimezone(VISIT_TZ).date()
    end = start + timedelta(days=2)
    response = client.post(
        "/api/v1/invitations/",
        {
            "buildingId": resident_world["building"].id,
            "visitorFullName": "Guest One",
            "visitorPhone": "0821234567",
            "visitStartDate": start.isoformat(),
            "visitEndDate": end.isoformat(),
        },
        format="json",
    )
    assert response.status_code == 201
    assert "code" in response.data
    invitation = Invitation.objects.get(id=response.data["invitation"]["id"])
    assert invitation.visitor.phone == "+27821234567"
    assert invitation.valid_from.astimezone(VISIT_TZ).date() == start
    assert invitation.expires_at.astimezone(VISIT_TZ).date() == end


@pytest.mark.django_db
def test_create_visitor_exceeds_max_stay(resident_world):
    client = _client(resident_world["resident"])
    start = timezone.now().astimezone(VISIT_TZ).date()
    end = start + timedelta(days=10)
    response = client.post(
        "/api/v1/invitations/",
        {
            "buildingId": resident_world["building"].id,
            "visitorFullName": "Long Stay",
            "visitorPhone": "0821234567",
            "visitStartDate": start.isoformat(),
            "visitEndDate": end.isoformat(),
        },
        format="json",
    )
    assert response.status_code == 400
    assert "7 days" in response.data["error"]


@pytest.mark.django_db
def test_create_visitor_requires_phone(resident_world):
    client = _client(resident_world["resident"])
    start = timezone.now().astimezone(VISIT_TZ).date()
    response = client.post(
        "/api/v1/invitations/",
        {
            "buildingId": resident_world["building"].id,
            "visitorFullName": "No Phone",
            "visitStartDate": start.isoformat(),
            "visitEndDate": start.isoformat(),
        },
        format="json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_create_visitor_end_before_start(resident_world):
    client = _client(resident_world["resident"])
    start = timezone.now().astimezone(VISIT_TZ).date()
    response = client.post(
        "/api/v1/invitations/",
        {
            "buildingId": resident_world["building"].id,
            "visitorFullName": "Bad Dates",
            "visitorPhone": "0821234567",
            "visitStartDate": start.isoformat(),
            "visitEndDate": (start - timedelta(days=1)).isoformat(),
        },
        format="json",
    )
    assert response.status_code == 400
