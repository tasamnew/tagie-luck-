from django.db import models
from django.conf import settings
from common.models import TimeStampedModel


class LegalAuthorization(TimeStampedModel):
    """Campaign-specific or platform-level legal authorization record."""
    STATUS_DRAFT = 'draft'
    STATUS_PENDING = 'pending_review'
    STATUS_VERIFIED = 'verified'
    STATUS_REJECTED = 'rejected'
    STATUS_EXPIRED = 'expired'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PENDING, 'Pending review'),
        (STATUS_VERIFIED, 'Verified'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_EXPIRED, 'Expired'),
    ]

    name = models.CharField(max_length=200)
    authority_name = models.CharField(max_length=200)
    reference_number = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
    document = models.FileField(upload_to='compliance/', null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='authorizations_verified'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.reference_number})"

    @property
    def is_valid(self):
        from django.utils import timezone
        today = timezone.localdate()
        if self.status != self.STATUS_VERIFIED:
            return False
        if self.valid_from and today < self.valid_from:
            return False
        if self.valid_to and today > self.valid_to:
            return False
        return True
