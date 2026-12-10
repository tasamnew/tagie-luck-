from django.db import models
from django.conf import settings
from common.models import TimeStampedModel


class Notification(TimeStampedModel):
    TYPE_SYSTEM = 'system'
    TYPE_CAMPAIGN = 'campaign'
    TYPE_DRAW = 'draw'
    TYPE_PAYMENT = 'payment'
    TYPE_SUPPORT = 'support'
    TYPE_CHOICES = [
        (TYPE_SYSTEM, 'System'),
        (TYPE_CAMPAIGN, 'Campaign'),
        (TYPE_DRAW, 'Draw'),
        (TYPE_PAYMENT, 'Payment'),
        (TYPE_SUPPORT, 'Support'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_SYSTEM)
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'is_read', 'created_at'])]

    def __str__(self):
        return f"Notif({self.user_id}): {self.title}"
