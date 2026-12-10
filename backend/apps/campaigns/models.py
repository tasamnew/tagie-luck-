from django.db import models
from django.conf import settings
from django.utils import timezone
from common.models import TimeStampedModel


class Campaign(TimeStampedModel):
    STATUS_DRAFT = 'draft'
    STATUS_PENDING_AUTH = 'pending_authorization'
    STATUS_PUBLISHED = 'published'
    STATUS_ACTIVE = 'active'
    STATUS_PAUSED = 'paused'
    STATUS_CLOSED = 'closed'
    STATUS_DRAW_READY = 'draw_ready'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PENDING_AUTH, 'Pending authorization'),
        (STATUS_PUBLISHED, 'Published'),
        (STATUS_ACTIVE, 'Active'),
        (STATUS_PAUSED, 'Paused'),
        (STATUS_CLOSED, 'Closed'),
        (STATUS_DRAW_READY, 'Draw ready'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    # Statuses that are safe to expose on public list/detail endpoints.
    # Drafts, pending authorization, paused and cancelled campaigns stay private.
    PUBLICLY_VISIBLE_STATUSES = frozenset({
        STATUS_PUBLISHED,
        STATUS_ACTIVE,
        STATUS_CLOSED,
        STATUS_DRAW_READY,
        STATUS_COMPLETED,
    })

    # Statuses that allow new entries (subject to dates and availability).
    OPEN_FOR_ENTRIES_STATUSES = frozenset({
        STATUS_PUBLISHED,
        STATUS_ACTIVE,
    })

    DRAW_TRIGGER_SOLD_OUT = 'sold_out'
    DRAW_TRIGGER_DEADLINE = 'deadline'
    DRAW_TRIGGER_MANUAL_REVIEW = 'manual_review'
    DRAW_TRIGGER_CHOICES = [
        (DRAW_TRIGGER_SOLD_OUT, 'When all valid tickets are sold'),
        (DRAW_TRIGGER_DEADLINE, 'At authorized closing time'),
        (DRAW_TRIGGER_MANUAL_REVIEW, 'Manual review after conditions met'),
    ]

    product = models.ForeignKey('products.Product', on_delete=models.PROTECT, related_name='campaigns')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField(blank=True)
    ticket_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='ETB')
    max_tickets = models.PositiveIntegerField()
    # Computed/cached counters (updated transactionally)
    tickets_sold_count = models.PositiveIntegerField(default=0)
    max_tickets_per_customer = models.PositiveIntegerField(default=0, help_text='0 = no limit')
    min_tickets_per_purchase = models.PositiveIntegerField(default=1)

    starts_at = models.DateTimeField(null=True, blank=True)
    closes_at = models.DateTimeField(null=True, blank=True)
    draw_date = models.DateTimeField(null=True, blank=True)

    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    draw_trigger = models.CharField(max_length=30, choices=DRAW_TRIGGER_CHOICES, default=DRAW_TRIGGER_DEADLINE)

    is_paid = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False)
    legal_authorization_verified = models.BooleanField(default=False)
    authorization_reference = models.CharField(max_length=200, blank=True)
    authorization = models.ForeignKey(
        'compliance.LegalAuthorization', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='campaigns'
    )

    terms_and_conditions = models.TextField(blank=True)
    eligibility_requirements = models.TextField(blank=True)
    participation_instructions = models.TextField(blank=True)
    refund_policy = models.TextField(blank=True)
    winner_selection_rules = models.TextField(blank=True)
    undersold_policy = models.TextField(blank=True, help_text='What happens if required ticket quantity is not sold')
    min_age = models.PositiveIntegerField(default=18)
    allow_public_winner_name = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='campaigns_created'
    )
    published_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def remaining_tickets(self):
        return max(self.max_tickets - self.tickets_sold_count, 0)

    @property
    def progress_percent(self):
        if self.max_tickets == 0:
            return 0
        return round((self.tickets_sold_count / self.max_tickets) * 100, 2)

    @property
    def is_sold_out(self):
        return self.remaining_tickets <= 0

    @property
    def is_publicly_visible(self):
        return self.status in self.PUBLICLY_VISIBLE_STATUSES

    @property
    def is_open_for_entries(self):
        now = timezone.now()
        if self.status not in self.OPEN_FOR_ENTRIES_STATUSES:
            return False
        if self.starts_at and now < self.starts_at:
            return False
        if self.closes_at and now > self.closes_at:
            return False
        if self.is_sold_out:
            return False
        return True

    def can_enable_paid(self):
        # Paid campaigns must remain disabled until legal authorization verified.
        if not self.is_paid:
            return True
        if self.is_demo:
            return True
        if settings.DEMO_MODE:
            # In global demo mode, paid-real campaigns are not allowed to go live.
            return False
        return self.legal_authorization_verified and bool(self.authorization_id)


class CampaignRule(TimeStampedModel):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='rules')
    key = models.CharField(max_length=100)
    value = models.JSONField(default=dict, blank=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('campaign', 'key')

    def __str__(self):
        return f"{self.campaign_id}:{self.key}"


class CampaignStatusHistory(TimeStampedModel):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='status_history')
    from_status = models.CharField(max_length=30, blank=True)
    to_status = models.CharField(max_length=30)
    reason = models.TextField(blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ['-created_at']
