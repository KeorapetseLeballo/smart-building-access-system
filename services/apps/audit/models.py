from django.conf import settings
from django.db import models

from apps.common.ids import generate_cuid


class AuditLogQuerySet(models.QuerySet):
    def delete(self):
        raise PermissionError("Audit logs are append-only")

    def update(self, **kwargs):
        raise PermissionError("Audit logs are append-only")


class AuditLogManager(models.Manager):
    def get_queryset(self):
        return AuditLogQuerySet(self.model, using=self._db)


class AuditLog(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=64)
    entity_type = models.CharField(max_length=64)
    entity_id = models.CharField(max_length=36, blank=True, null=True)
    metadata = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = AuditLogManager()

    class Meta:
        db_table = "audit_logs"
        indexes = [
            models.Index(fields=["entity_type", "entity_id"]),
            models.Index(fields=["actor_user"]),
        ]

    def save(self, *args, **kwargs):
        if self._state.adding:
            return super().save(*args, **kwargs)
        raise PermissionError("Audit logs are append-only")

    def delete(self, *args, **kwargs):
        raise PermissionError("Audit logs are append-only")
