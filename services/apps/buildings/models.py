from django.conf import settings
from django.db import models

from apps.common.ids import generate_cuid


class Organisation(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "organisations"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Building(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    organisation = models.ForeignKey(
        Organisation,
        on_delete=models.CASCADE,
        related_name="buildings",
    )
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=255)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    geofence_radius_meters = models.PositiveIntegerField(blank=True, null=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "buildings"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["organisation"]),
        ]

    def __str__(self) -> str:
        return self.name


class BuildingResident(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="residents")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="building_residents",
    )
    unit_number = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "building_residents"
        constraints = [
            models.UniqueConstraint(
                fields=["building", "user"],
                name="unique_building_resident",
            )
        ]
        indexes = [
            models.Index(fields=["building"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} @ {self.building_id} ({self.unit_number})"


class BuildingSecurity(models.Model):
    """Per-building assignment for security personnel."""

    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="security_staff")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="building_security",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "building_security"
        constraints = [
            models.UniqueConstraint(
                fields=["building", "user"],
                name="unique_building_security",
            )
        ]
        indexes = [
            models.Index(fields=["building"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} security @ {self.building_id}"


class BuildingManager(models.Model):
    """Per-building assignment for building managers."""

    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="managers")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="building_managers",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "building_managers"
        constraints = [
            models.UniqueConstraint(
                fields=["building", "user"],
                name="unique_building_manager",
            )
        ]
        indexes = [
            models.Index(fields=["building"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} manager @ {self.building_id}"


class AccessPolicy(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    building = models.OneToOneField(
        Building,
        on_delete=models.CASCADE,
        related_name="access_policy",
    )
    max_invitations_per_day = models.PositiveIntegerField(default=5)
    delivery_validity_minutes = models.PositiveIntegerField(default=20)
    visitor_code_length = models.PositiveIntegerField(default=6)
    photo_retention_days = models.PositiveIntegerField(default=90)
    max_visitor_stay_days = models.PositiveIntegerField(default=7)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "access_policies"

    def __str__(self) -> str:
        return f"Policy for {self.building_id}"
