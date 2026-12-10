from django.db import models
from django.conf import settings
from django.utils import timezone
from common.models import TimeStampedModel
import secrets


def generate_ticket_number():
    # 12-char alphanumeric, human-friendly (no ambiguous chars)
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return ''.join(secrets.choice(alphabet) for _ in range(12))


class Ticket(TimeStampedModel):
    STATUS_RESERVED = 'reserved'      # created while payment pending (optional)
    STATUS_CONFIRMED = 'confirmed'    # payment verified
    STATUS_CANCELLED = 'cancelled'
    STATUS_REFUNDED = 'refunded'
    STATUS_CHOICES = [
        (STATUS_RESERVED, 'Reserved'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_REFUNDED, 'Refunded'),
    ]

    campaign = models.ForeignKey('campaigns.Campaign', on_delete=models.PROTECT, related_name='tickets')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='tickets')
    # Links ticket to the payment request that purchased it (supports multi-ticket purchases).
    source_payment = models.ForeignKey('payments.Payment', on_delete=models.PROTECT, related_name='purchased_tickets', null=True, blank=True)
    ticket_number = models.CharField(max_length=32, unique=True, default=generate_ticket_number)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_RESERVED)
    # price snapshot
    price_amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='ETB')
    is_demo = models.BooleanField(default=False)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['campaign', 'status']),
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['ticket_number']),
        ]
        constraints = [
            # Prevent the same confirmed payment from being attached twice handled in Payment; 
            # ticket_number uniqueness is enforced globally.
        ]

    def __str__(self):
        return f"{self.ticket_number} ({self.campaign_id})"

    def confirm(self):
        if self.status != self.STATUS_CONFIRMED:
            self.status = self.STATUS_CONFIRMED
            self.confirmed_at = timezone.now()
            self.save(update_fields=['status', 'confirmed_at', 'updated_at'])

    @property
    def is_eligible_for_draw(self):
        return self.status == self.STATUS_CONFIRMED
