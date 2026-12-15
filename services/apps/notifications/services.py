"""In-app notification create, list, mark-read, and WebSocket push."""

from __future__ import annotations

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone as dj_timezone

from apps.access.models import Invitation
from apps.common.exceptions import GatePassError
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)

TYPE_GUEST_ARRIVED = "GUEST_ARRIVED"


def notification_payload(notification: Notification) -> dict:
    return {
        "id": notification.id,
        "type": notification.type,
        "title": notification.title,
        "body": notification.body,
        "read_at": notification.read_at,
        "created_at": notification.created_at,
    }


def create_notification(*, user_id: str, type: str, title: str, body: str) -> Notification:
    return Notification.objects.create(
        user_id=user_id,
        type=type,
        title=title,
        body=body,
    )


def list_notifications(user_id: str, *, unread_only: bool = False) -> QuerySet[Notification]:
    qs = Notification.objects.filter(user_id=user_id)
    if unread_only:
        qs = qs.filter(read_at__isnull=True)
    return qs


def mark_read(user_id: str, notification_id: str) -> Notification:
    try:
        notification = Notification.objects.get(id=notification_id, user_id=user_id)
    except Notification.DoesNotExist as exc:
        raise GatePassError("Notification not found", 404) from exc
    if notification.read_at is None:
        notification.read_at = dj_timezone.now()
        notification.save(update_fields=["read_at"])
    return notification


def mark_all_read(user_id: str) -> int:
    return Notification.objects.filter(user_id=user_id, read_at__isnull=True).update(
        read_at=dj_timezone.now()
    )


def push_notification_ws(user_id: str, notification: Notification) -> None:
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    try:
        async_to_sync(channel_layer.group_send)(
            f"user_{user_id}",
            {
                "type": "notification.message",
                "notification": notification_payload(notification),
            },
        )
    except Exception:
        logger.exception("Failed to push notification over WebSocket")


def notify_guest_arrived(invitation: Invitation) -> Notification:
    """Persist arrival notification; schedule WebSocket push after commit."""
    visitor_name = invitation.visitor.full_name
    building_name = invitation.building.name
    notification = create_notification(
        user_id=invitation.resident_id,
        type=TYPE_GUEST_ARRIVED,
        title="Guest arrived",
        body=f"{visitor_name} has arrived at {building_name}.",
    )
    user_id = invitation.resident_id
    notification_id = notification.id

    def _push() -> None:
        try:
            note = Notification.objects.get(id=notification_id)
            push_notification_ws(user_id, note)
        except Exception:
            logger.exception("Failed to push guest-arrived notification")

    transaction.on_commit(_push)
    return notification
