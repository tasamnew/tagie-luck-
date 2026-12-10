from django.db import models
from django.conf import settings
from common.models import TimeStampedModel


class PaymentMethod(TimeStampedModel):
    PROVIDER_TELEBIRR = 'telebirr'
    PROVIDER_CBE_BIRR = 'cbe_birr'
    PROVIDER_BANK = 'bank_transfer'
    PROVIDER_OTHER = 'other'
    PROVIDER_CHOICES = [
        (PROVIDER_TELEBIRR, 'Telebirr'),
        (PROVIDER_CBE_BIRR, 'CBE Birr'),
        (PROVIDER_BANK, 'Bank Transfer'),
        (PROVIDER_OTHER, 'Other'),
    ]

    name = models.CharField(max_length=100)
    provider_type = models.CharField(max_length=30, choices=PROVIDER_CHOICES, default=PROVIDER_OTHER)
    account_holder_name = models.CharField(max_length=150)
    account_number = models.CharField(max_length=120, help_text='Account number or payment phone number')
    instructions = models.TextField(blank=True)
    logo = models.ImageField(upload_to='payment_methods/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    # Optional: restrict to specific campaigns; empty means available for all active campaigns.
    campaigns = models.ManyToManyField('campaigns.Campaign', blank=True, related_name='payment_methods')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.account_number})"


class Payment(TimeStampedModel):
    PROVIDER_TELEBIRR = 'telebirr'
    PROVIDER_CBE_BIRR = 'cbe_birr'
    PROVIDER_SANDBOX = 'sandbox'
    PROVIDER_MANUAL = 'manual'
    PROVIDER_CHOICES = [
        (PROVIDER_TELEBIRR, 'Telebirr'),
        (PROVIDER_CBE_BIRR, 'CBE Birr'),
        (PROVIDER_SANDBOX, 'Sandbox (Demo)'),
        (PROVIDER_MANUAL, 'Manual (Admin verified)'),
    ]

    STATUS_INITIATED = 'initiated'
    STATUS_PENDING = 'pending'          # awaiting admin approval
    STATUS_VERIFIED = 'verified'        # legacy/auto-verified (sandbox)
    STATUS_APPROVED = 'approved'        # admin approved
    STATUS_REJECTED = 'rejected'
    STATUS_FAILED = 'failed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_REFUNDED = 'refunded'
    STATUS_CHOICES = [
        (STATUS_INITIATED, 'Initiated'),
        (STATUS_PENDING, 'Pending'),
        (STATUS_VERIFIED, 'Verified'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_REFUNDED, 'Refunded'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='payments')
    campaign = models.ForeignKey('campaigns.Campaign', on_delete=models.PROTECT, related_name='payments')
    # Backward-compat: first ticket. For multi-ticket purchases see Ticket.payment.
    ticket = models.OneToOneField('tickets.Ticket', on_delete=models.PROTECT, related_name='payment', null=True, blank=True)
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')

    provider = models.CharField(max_length=30, choices=PROVIDER_CHOICES, default=PROVIDER_SANDBOX)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='ETB')
    quantity = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_INITIATED)

    # provider refs / customer proof
    transaction_reference = models.CharField(max_length=120, unique=True)  # system reference
    provider_transaction_id = models.CharField(max_length=120, blank=True)
    customer_transaction_reference = models.CharField(max_length=120, blank=True)
    proof_image = models.ImageField(upload_to='payment_proofs/', null=True, blank=True)
    idempotency_key = models.CharField(max_length=120, unique=True)
    verification_payload = models.JSONField(default=dict, blank=True)
    failure_reason = models.CharField(max_length=255, blank=True)
    review_note = models.TextField(blank=True)

    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='payments_verified'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='payments_reviewed'
    )
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['campaign', 'status']),
            models.Index(fields=['user', 'created_at']),
        ]

    def __str__(self):
        return f"{self.transaction_reference} ({self.status})"

    @property
    def is_approved(self):
        return self.status in {self.STATUS_VERIFIED, self.STATUS_APPROVED}


class Refund(TimeStampedModel):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_PROCESSED = 'processed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_PROCESSED, 'Processed'),
    ]

    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name='refunds')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='refunds_requested')
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='refunds_processed')
    processed_at = models.DateTimeField(null=True, blank=True)
    reference = models.CharField(max_length=120, unique=True)

    def __str__(self):
        return f"Refund {self.reference} ({self.status})"
