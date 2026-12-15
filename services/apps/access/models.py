from django.conf import settings
from django.db import models

from apps.common.ids import generate_cuid


class InvitationType(models.TextChoices):
    RESIDENT_VISITOR = "RESIDENT_VISITOR", "Resident visitor"
    DELIVERY = "DELIVERY", "Delivery"
    UBER = "UBER", "Ride-share"


class InvitationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACTIVE = "ACTIVE", "Active"
    ENTERED = "ENTERED", "Entered"
    COMPLETED = "COMPLETED", "Completed"
    EXPIRED = "EXPIRED", "Expired"
    CANCELLED = "CANCELLED", "Cancelled"


class AccessEventType(models.TextChoices):
    ENTRY = "ENTRY", "Entry"
    EXIT = "EXIT", "Exit"
    MANUAL_OVERRIDE = "MANUAL_OVERRIDE", "Manual override"


class Visitor(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=40, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "visitors"

    def __str__(self) -> str:
        return self.full_name


class Invitation(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    building = models.ForeignKey(
        "buildings.Building",
        on_delete=models.CASCADE,
        related_name="invitations",
    )
    resident = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="invitations",
    )
    visitor = models.ForeignKey(Visitor, on_delete=models.CASCADE, related_name="invitations")
    invitation_type = models.CharField(max_length=32, choices=InvitationType.choices)
    status = models.CharField(
        max_length=20,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
        db_index=True,
    )
    valid_from = models.DateTimeField()
    expires_at = models.DateTimeField()
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "invitations"
        indexes = [
            models.Index(fields=["building", "status"]),
            models.Index(fields=["resident", "status"]),
            models.Index(fields=["status", "expires_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.invitation_type} {self.id}"


class AccessCredential(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    invitation = models.OneToOneField(
        Invitation,
        on_delete=models.CASCADE,
        related_name="credential",
    )
    code_hash = models.CharField(max_length=255)
    code_lookup = models.CharField(max_length=64, db_index=True)
    redeemed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "access_credentials"


class AccessEvent(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    invitation = models.ForeignKey(
        Invitation,
        on_delete=models.CASCADE,
        related_name="access_events",
    )
    visitor = models.ForeignKey(Visitor, on_delete=models.CASCADE, related_name="access_events")
    security_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="access_events",
    )
    event_type = models.CharField(max_length=32, choices=AccessEventType.choices)
    event_timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "access_events"
        indexes = [
            models.Index(fields=["invitation", "event_timestamp"]),
            models.Index(fields=["visitor"]),
            models.Index(fields=["security_user"]),
            models.Index(fields=["event_type", "event_timestamp"]),
        ]


class VisitorPhoto(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    invitation = models.ForeignKey(Invitation, on_delete=models.CASCADE, related_name="photos")
    access_event = models.ForeignKey(
        AccessEvent,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="photos",
    )
    storage_path = models.CharField(max_length=512)
    captured_at = models.DateTimeField(auto_now_add=True)
    captured_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="captured_photos",
    )

    class Meta:
        db_table = "visitor_photos"
        indexes = [models.Index(fields=["invitation"])]
