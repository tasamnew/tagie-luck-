from django.db import models
from django.conf import settings


class AuditLog(models.Model):
    """Immutable-ish audit log. Records are append-only by convention."""
    created_at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=100, blank=True)
    message = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['action', 'created_at']), models.Index(fields=['target_type', 'target_id'])]

    def __str__(self):
        return f"[{self.created_at}] {self.action} {self.target_type}:{self.target_id}"
