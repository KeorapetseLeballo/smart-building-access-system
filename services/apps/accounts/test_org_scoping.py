import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.buildings.models import AccessPolicy, Building, BuildingManager, Organisation


@pytest.fixture
def orgs(db):
    org_a = Organisation.objects.create(name="Org A")
    org_b = Organisation.objects.create(name="Org B")
    building_a = Building.objects.create(organisation=org_a, name="A1", address="1 A")
    AccessPolicy.objects.create(building=building_a)
    building_b = Building.objects.create(organisation=org_b, name="B1", address="1 B")
    AccessPolicy.objects.create(building=building_b)
    admin_a = User.objects.create_user(
        email="admin-a@test.local",
        password="Password123!",
        full_name="Admin A",
        role=Role.ADMIN,
        organisation=org_a,
    )
    admin_b = User.objects.create_user(
        email="admin-b@test.local",
        password="Password123!",
        full_name="Admin B",
        role=Role.ADMIN,
        organisation=org_b,
    )
    manager = User.objects.create_user(
        email="mgr@test.local",
        password="Password123!",
        full_name="Manager",
        role=Role.BUILDING_MANAGER,
        organisation=org_a,
    )
    BuildingManager.objects.create(building=building_a, user=manager)
    platform = User.objects.create_user(
        email="plat@test.local",
        password="Password123!",
        full_name="Platform",
        role=Role.PLATFORM_SUPER_ADMIN,
        is_staff=True,
        is_superuser=True,
    )
    return {
        "org_a": org_a,
        "org_b": org_b,
        "building_a": building_a,
        "building_b": building_b,
        "admin_a": admin_a,
        "admin_b": admin_b,
        "manager": manager,
        "platform": platform,
    }


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_org_admin_lists_only_own_buildings(orgs):
    client = _client(orgs["admin_a"])
    response = client.get("/api/v1/buildings/")
    assert response.status_code == 200
    ids = {row["id"] for row in response.json()}
    assert orgs["building_a"].id in ids
    assert orgs["building_b"].id not in ids


@pytest.mark.django_db
def test_building_manager_scoped_buildings(orgs):
    client = _client(orgs["manager"])
    response = client.get("/api/v1/buildings/")
    assert response.status_code == 200
    ids = {row["id"] for row in response.json()}
    assert ids == {orgs["building_a"].id}


@pytest.mark.django_db
def test_platform_lists_organisations(orgs):
    client = _client(orgs["platform"])
    response = client.get("/api/v1/organisations/")
    assert response.status_code == 200
    assert len(response.json()) >= 2


@pytest.mark.django_db
def test_org_admin_cannot_list_organisations(orgs):
    client = _client(orgs["admin_a"])
    response = client.get("/api/v1/organisations/")
    assert response.status_code == 403
