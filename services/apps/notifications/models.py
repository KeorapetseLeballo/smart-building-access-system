from django.conf import settings
from django.db import models

from apps.common.ids import generate_cuid


class Notification(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    type = models.CharField(max_length=64)
    title = models.CharField(max_length=200)
    body = models.TextField()
    read_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        indexes = [models.Index(fields=["user", "read_at"])]
        ordering = ["-created_at"]
