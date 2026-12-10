from django.db import models
from django.conf import settings
from django.utils import timezone
from common.models import TimeStampedModel


class DrawRecord(TimeStampedModel):
    STATUS_GENERATED = 'generated'      # winner selected by backend
    STATUS_PUBLISHED = 'published'      # visible to public
    STATUS_VOIDED = 'voided'            # exceptional, requires audit trail; does NOT auto-replace
    STATUS_CHOICES = [
        (STATUS_GENERATED, 'Generated'),
        (STATUS_PUBLISHED, 'Published'),
        (STATUS_VOIDED, 'Voided'),
    ]

    campaign = models.OneToOneField('campaigns.Campaign', on_delete=models.PROTECT, related_name='draw_record')
    eligible_tickets_count = models.PositiveIntegerField()
    # The actual winner selection - set once.
    winning_ticket = models.ForeignKey('tickets.Ticket', on_delete=models.PROTECT, related_name='won_draws')
    winning_ticket_number = models.CharField(max_length=32)  # denormalized for audit/display
    winner_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='draw_wins')

    selection_method = models.CharField(max_length=100, default='secrets.SystemRandom')
    selected_at = models.DateTimeField(default=timezone.now)
    selected_by_system = models.BooleanField(default=True)
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='draws_triggered'
    )

    # Audit/verifiability metadata
    eligibility_snapshot_hash = models.CharField(max_length=128, blank=True)
    public_seed_hash = models.CharField(max_length=128, blank=True)
    reveal_seed = models.CharField(max_length=128, blank=True)  # revealed after publish
    notes = models.TextField(blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_GENERATED)
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='draws_published'
    )

    class Meta:
        ordering = ['-selected_at']

    def __str__(self):
        return f"Draw({self.campaign_id}) -> {self.winning_ticket_number}"

    def save(self, *args, **kwargs):
        # Immutability guard: once created, the winning ticket/campaign cannot be changed.
        if self.pk:
            old = DrawRecord.objects.filter(pk=self.pk).first()
            if old:
                immutable_fields = [
                    'campaign_id', 'winning_ticket_id', 'winning_ticket_number',
                    'winner_user_id', 'eligible_tickets_count', 'selected_at',
                    'selection_method', 'eligibility_snapshot_hash', 'public_seed_hash', 'reveal_seed'
                ]
                for field in immutable_fields:
                    if getattr(old, field) != getattr(self, field):
                        raise ValueError(f"DrawRecord field '{field}' is immutable after creation.")
        super().save(*args, **kwargs)


class Winner(TimeStampedModel):
    CLAIM_PENDING = 'pending'
    CLAIM_CLAIMED = 'claimed'
    CLAIM_CONTACTED = 'contacted'
    CLAIM_VERIFIED = 'verified'
    CLAIM_PRIZE_DELIVERED = 'prize_delivered'
    CLAIM_CLOSED = 'closed'
    CLAIM_CHOICES = [
        (CLAIM_PENDING, 'Pending'),
        (CLAIM_CLAIMED, 'Claimed by winner'),
        (CLAIM_CONTACTED, 'Contacted'),
        (CLAIM_VERIFIED, 'Verified'),
        (CLAIM_PRIZE_DELIVERED, 'Prize delivered'),
        (CLAIM_CLOSED, 'Closed'),
    ]

    draw_record = models.OneToOneField(DrawRecord, on_delete=models.PROTECT, related_name='winner')
    campaign = models.ForeignKey('campaigns.Campaign', on_delete=models.PROTECT, related_name='winners')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='winner_records')
    ticket = models.ForeignKey('tickets.Ticket', on_delete=models.PROTECT, related_name='winner_records')
    public_display_name = models.CharField(max_length=120)
    claim_status = models.CharField(max_length=30, choices=CLAIM_CHOICES, default=CLAIM_PENDING)
    claimed_at = models.DateTimeField(null=True, blank=True)
    prize_given_at = models.DateTimeField(null=True, blank=True)
    contacted_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Winner {self.public_display_name} - {self.campaign}"

    @property
    def is_claimed(self):
        return self.claimed_at is not None

    @property
    def is_prize_given(self):
        return self.prize_given_at is not None
