import secrets
import uuid
from decimal import Decimal
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.auditlog.utils import log_action
from apps.campaigns.models import Campaign
from apps.notifications.models import Notification
from apps.payments.models import Payment, PaymentMethod
from apps.tickets.models import Ticket


class PaymentError(Exception):
    pass


def _make_reference(prefix='TL'):
    return f"{prefix}-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:12].upper()}"


def _make_ticket_number():
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return ''.join(secrets.choice(alphabet) for _ in range(12))


def _reserve_ticket_numbers(quantity):
    # Generate unique ticket numbers (best-effort; DB unique constraint is final guard).
    numbers = set()
    while len(numbers) < quantity:
        numbers.add(
            Ticket.generate_ticket_number()
            if hasattr(Ticket, 'generate_ticket_number')
            else _make_ticket_number()
        )
    return list(numbers)


@transaction.atomic
def initiate_payment(
    *,
    user,
    campaign_id,
    provider=Payment.PROVIDER_SANDBOX,
    idempotency_key=None,
    request=None,
):
    """
    Legacy/simple flow (used by demo sandbox). Creates a pending payment for 1 ticket.
    For manual proof flow use create_payment_request().
    """
    campaign = Campaign.objects.select_for_update().get(pk=campaign_id)

    if not campaign.is_open_for_entries:
        raise PaymentError('Campaign is not open for entries.')
    if campaign.is_paid and not campaign.is_demo and not campaign.can_enable_paid():
        raise PaymentError('Paid campaign is not legally authorized for real-money participation.')
    if campaign.remaining_tickets <= 0:
        raise PaymentError('No tickets remaining.')

    is_demo = bool(campaign.is_demo or settings.DEMO_MODE or provider == Payment.PROVIDER_SANDBOX)
    if campaign.is_paid and not is_demo and provider == Payment.PROVIDER_SANDBOX:
        raise PaymentError('Sandbox provider cannot be used for real paid campaigns.')

    if not idempotency_key:
        idempotency_key = str(uuid.uuid4())

    existing = Payment.objects.filter(idempotency_key=idempotency_key, user=user).first()
    if existing:
        return existing, False

    # Do NOT issue confirmed ticket here. Create pending payment record only.
    payment = Payment.objects.create(
        user=user,
        campaign=campaign,
        ticket=None,
        provider=provider,
        amount=campaign.ticket_price,
        currency=campaign.currency,
        quantity=1,
        status=Payment.STATUS_PENDING,
        transaction_reference=_make_reference('PAY'),
        idempotency_key=idempotency_key,
        is_demo=is_demo,
    )

    log_action(
        actor=user,
        action='payment.initiated',
        target=payment,
        request=request,
        message=f'Payment initiated for campaign {campaign.id}',
        metadata={
            'campaign_id': campaign.id,
            'provider': provider,
            'is_demo': is_demo,
            'quantity': 1,
        },
    )
    return payment, True


@transaction.atomic
def create_payment_request(
    *,
    user,
    campaign_id,
    payment_method_id,
    quantity,
    customer_transaction_reference,
    proof_image,
    request=None,
):
    """Customer submits manual payment proof for admin verification. No tickets issued."""
    campaign = Campaign.objects.select_for_update().get(pk=campaign_id)

    if not campaign.is_open_for_entries:
        raise PaymentError('Campaign is not open for entries.')
    if campaign.is_paid and not campaign.is_demo and not campaign.can_enable_paid():
        raise PaymentError('Paid campaign is not legally authorized for real-money participation.')
    if quantity < 1:
        raise PaymentError('Quantity must be at least 1.')
    if quantity < (campaign.min_tickets_per_purchase or 1):
        raise PaymentError(f'Minimum tickets per purchase is {campaign.min_tickets_per_purchase}.')
    if campaign.max_tickets_per_customer and quantity > campaign.max_tickets_per_customer:
        raise PaymentError(f'Maximum tickets per customer is {campaign.max_tickets_per_customer}.')

    # Enforce per-customer limit across confirmed+pending requests (prevents over-requesting)
    if campaign.max_tickets_per_customer:
        existing_qty = Ticket.objects.filter(
            campaign=campaign,
            user=user,
            status__in=[Ticket.STATUS_CONFIRMED, Ticket.STATUS_RESERVED],
        ).count()
        pending_qty = (
            Payment.objects.filter(
                campaign=campaign,
                user=user,
                status=Payment.STATUS_PENDING,
            )
            .aggregate(s=Sum('quantity'))['s']
            or 0
        )
        if existing_qty + pending_qty + quantity > campaign.max_tickets_per_customer:
            raise PaymentError(
                'This request exceeds the maximum tickets allowed per customer for this campaign.'
            )

    if campaign.remaining_tickets < quantity:
        raise PaymentError('Not enough tickets remaining for this quantity.')

    if not customer_transaction_reference or not str(customer_transaction_reference).strip():
        raise PaymentError('Transaction reference number is required.')
    if not proof_image:
        raise PaymentError('Payment screenshot/proof is required.')

    pm = PaymentMethod.objects.filter(pk=payment_method_id, is_active=True).first()
    if not pm:
        raise PaymentError('Selected payment method is not available.')
    # if method restricted to campaigns, enforce
    if pm.campaigns.exists() and not pm.campaigns.filter(pk=campaign.id).exists():
        raise PaymentError('Selected payment method is not available for this campaign.')

    is_demo = bool(campaign.is_demo or settings.DEMO_MODE)

    amount = campaign.ticket_price * Decimal(quantity)
    payment = Payment.objects.create(
        user=user,
        campaign=campaign,
        payment_method=pm,
        provider=(
            pm.provider_type
            if pm.provider_type in dict(Payment.PROVIDER_CHOICES)
            else Payment.PROVIDER_MANUAL
        ),
        amount=amount,
        currency=campaign.currency,
        quantity=quantity,
        status=Payment.STATUS_PENDING,
        transaction_reference=_make_reference('PR'),
        customer_transaction_reference=str(customer_transaction_reference).strip(),
        proof_image=proof_image,
        idempotency_key=str(uuid.uuid4()),
        is_demo=is_demo,
    )

    log_action(
        actor=user,
        action='payment.submitted',
        target=payment,
        request=request,
        message=f'Payment proof submitted for campaign {campaign.id} (qty={quantity})',
        metadata={
            'campaign_id': campaign.id,
            'quantity': quantity,
            'payment_method_id': pm.id,
        },
    )

    # Notify admins/staff
    User = get_user_model()
    staff_users = User.objects.filter(is_staff=True, is_active=True)
    Notification.objects.bulk_create([
        Notification(
            user=u,
            type=Notification.TYPE_PAYMENT,
            title='New payment proof submitted',
            message=(
                f'{user.username} submitted payment {payment.transaction_reference} '
                f'for "{campaign.title}" (qty {quantity}).'
            ),
            link='/admin',
            metadata={'payment_id': payment.id, 'campaign_id': campaign.id},
        )
        for u in staff_users[:50]
    ])

    return payment


@transaction.atomic
def approve_payment(*, payment_id, actor, request=None, review_note='', allow_demo_sandbox=False):
    """Admin approves a pending payment, issues tickets atomically, and triggers draw when full."""
    # NOTE: Do not select_related('payment_method') here. It is a nullable FK,
    # so PostgreSQL would build a LEFT OUTER JOIN, and SELECT ... FOR UPDATE
    # cannot lock the nullable side of an outer join. Lock only the payment row
    # (campaign/user are non-nullable FKs, so their joins are inner joins).
    payment = (
        Payment.objects.select_for_update()
        .select_related('campaign', 'user')
        .get(pk=payment_id)
    )
    is_demo_sandbox = (
        allow_demo_sandbox
        and payment.provider == Payment.PROVIDER_SANDBOX
        and (settings.DEMO_MODE or payment.is_demo)
    )
    if not is_demo_sandbox and not (actor and (actor.is_staff or actor.is_superuser)):
        raise PaymentError('Only authorized administrators can approve payments.')

    if payment.status in {Payment.STATUS_APPROVED, Payment.STATUS_VERIFIED}:
        return payment, []  # idempotent
    if payment.status == Payment.STATUS_REJECTED:
        raise PaymentError('Rejected payment cannot be approved directly; ask customer to resubmit.')
    if payment.status not in {Payment.STATUS_PENDING, Payment.STATUS_INITIATED}:
        raise PaymentError(f'Cannot approve payment in status {payment.status}.')

    campaign = Campaign.objects.select_for_update().get(pk=payment.campaign_id)

    # Prevent overselling (count confirmed tickets as source of truth)
    confirmed_count = Ticket.objects.filter(campaign=campaign, status=Ticket.STATUS_CONFIRMED).count()
    available = campaign.max_tickets - confirmed_count
    if payment.quantity > available:
        raise PaymentError(f'Not enough tickets available. Remaining: {available}.')

    # Prevent duplicate approval / duplicate ticket issuance
    existing_tickets = Ticket.objects.filter(
        source_payment=payment,
        status=Ticket.STATUS_CONFIRMED,
    ).count()
    if existing_tickets > 0:
        payment.status = Payment.STATUS_APPROVED
        payment.reviewed_at = payment.reviewed_at or timezone.now()
        payment.reviewed_by = payment.reviewed_by or actor
        payment.verified_at = payment.verified_at or payment.reviewed_at
        payment.verified_by = payment.verified_by or actor
        payment.review_note = review_note or payment.review_note
        payment.save()
        return payment, list(Ticket.objects.filter(source_payment=payment))

    tickets = []
    for _ in range(payment.quantity):
        for _attempt in range(5):
            try:
                t = Ticket.objects.create(
                    campaign=campaign,
                    user=payment.user,
                    source_payment=payment,
                    status=Ticket.STATUS_CONFIRMED,
                    price_amount=campaign.ticket_price,
                    currency=campaign.currency,
                    is_demo=payment.is_demo,
                    confirmed_at=timezone.now(),
                    ticket_number=_make_ticket_number(),
                )
                tickets.append(t)
                break
            except Exception:
                if _attempt == 4:
                    raise
        else:
            raise PaymentError('Could not generate a unique ticket number.')

    # Backward compat: first ticket linked to payment.ticket
    if tickets:
        payment.ticket = tickets[0]

    payment.status = Payment.STATUS_APPROVED
    payment.reviewed_at = timezone.now()
    payment.reviewed_by = actor
    payment.verified_at = payment.reviewed_at
    payment.verified_by = actor
    payment.review_note = review_note
    if not payment.provider_transaction_id and payment.customer_transaction_reference:
        payment.provider_transaction_id = payment.customer_transaction_reference
    payment.save()

    campaign.tickets_sold_count = Ticket.objects.filter(
        campaign=campaign,
        status=Ticket.STATUS_CONFIRMED,
    ).count()
    campaign.save(update_fields=['tickets_sold_count', 'updated_at'])

    log_action(
        actor=actor,
        action='payment.approved',
        target=payment,
        request=request,
        message=f'Payment approved; {len(tickets)} ticket(s) issued.',
        metadata={
            'campaign_id': campaign.id,
            'payment_id': payment.id,
            'ticket_ids': [t.id for t in tickets],
            'quantity': payment.quantity,
        },
    )

    Notification.objects.create(
        user=payment.user,
        type=Notification.TYPE_PAYMENT,
        title='Payment approved - tickets issued',
        message=(
            f'Your payment {payment.transaction_reference} for "{campaign.title}" was approved. '
            f'{len(tickets)} ticket(s) were issued.'
        ),
        link='/my-tickets',
        metadata={'payment_id': payment.id, 'ticket_numbers': [t.ticket_number for t in tickets]},
    )

    # Automatically run draw when all tickets are sold and trigger is set to sold_out
    if (
        campaign.draw_trigger == Campaign.DRAW_TRIGGER_SOLD_OUT
        and campaign.max_tickets > 0
        and campaign.tickets_sold_count >= campaign.max_tickets
        and not hasattr(campaign, 'draw_record')
    ):
        from apps.draws.services import DrawError, run_automatic_draw

        try:
            run_automatic_draw(
                campaign_id=campaign.id,
                actor=None,
                request=request,
                force=False,
                auto_publish=True,
            )
        except DrawError as exc:
            log_action(
                actor=actor,
                action='draw.auto_trigger_deferred',
                target=campaign,
                request=request,
                message=f'Sold-out draw could not run yet for campaign {campaign.id}: {exc}',
                metadata={
                    'campaign_id': campaign.id,
                    'tickets_sold_count': campaign.tickets_sold_count,
                },
            )

    return payment, tickets


@transaction.atomic
def reject_payment(*, payment_id, actor, reason='', request=None):
    """Admin rejects a pending payment with explanation."""
    if not (actor and (actor.is_staff or actor.is_superuser)):
        raise PaymentError('Only authorized administrators can reject payments.')
    if not reason or not str(reason).strip():
        raise PaymentError('A rejection explanation is required.')

    payment = (
        Payment.objects.select_for_update()
        .select_related('campaign', 'user')
        .get(pk=payment_id)
    )
    if payment.status in {Payment.STATUS_APPROVED, Payment.STATUS_VERIFIED}:
        raise PaymentError('Approved/verified payments cannot be rejected.')
    if payment.status == Payment.STATUS_REJECTED:
        return payment  # idempotent

    payment.status = Payment.STATUS_REJECTED
    payment.review_note = str(reason).strip()
    payment.reviewed_at = timezone.now()
    payment.reviewed_by = actor
    payment.failure_reason = str(reason).strip()[:255]
    payment.save()

    log_action(
        actor=actor,
        action='payment.rejected',
        target=payment,
        request=request,
        message=f'Payment rejected: {payment.review_note}',
        metadata={'campaign_id': payment.campaign_id, 'payment_id': payment.id},
    )

    Notification.objects.create(
        user=payment.user,
        type=Notification.TYPE_PAYMENT,
        title='Payment rejected',
        message=(
            f'Your payment {payment.transaction_reference} for "{payment.campaign.title}" was rejected. '
            f'Reason: {payment.review_note}. Please correct the issue and resubmit.'
        ),
        link='/my-tickets',
        metadata={'payment_id': payment.id},
    )
    return payment


@transaction.atomic
def verify_payment(
    *,
    payment_id,
    provider_transaction_id='',
    verification_payload=None,
    actor=None,
    request=None,
):
    """
    Backward-compatible verification path.
    - Sandbox/demo: auto-approve.
    - Manual: admin-approved.
    - Real providers: require server-to-server confirmation payload.
    """
    payment = (
        Payment.objects.select_for_update()
        .select_related('campaign', 'user')
        .get(pk=payment_id)
    )

    if payment.status in {Payment.STATUS_VERIFIED, Payment.STATUS_APPROVED}:
        return payment  # idempotent
    if payment.status in {
        Payment.STATUS_FAILED,
        Payment.STATUS_CANCELLED,
        Payment.STATUS_REFUNDED,
        Payment.STATUS_REJECTED,
    }:
        raise PaymentError(f'Cannot verify payment in status {payment.status}.')

    payload = verification_payload or {}
    if payment.provider == Payment.PROVIDER_SANDBOX:
        if not (settings.DEMO_MODE or payment.is_demo):
            raise PaymentError('Sandbox verification is not allowed outside demo mode.')
        verified_ok = True
    elif payment.provider in {Payment.PROVIDER_TELEBIRR, Payment.PROVIDER_CBE_BIRR}:
        verified_ok = bool(payload.get('provider_confirmed') is True and provider_transaction_id)
        if not verified_ok:
            raise PaymentError('Provider confirmation is required. Unverified callbacks cannot confirm tickets.')
    elif payment.provider == Payment.PROVIDER_MANUAL:
        verified_ok = actor is not None and (actor.is_staff or actor.is_superuser)
        if not verified_ok:
            raise PaymentError('Manual verification requires an authorized admin.')
    else:
        verified_ok = actor is not None and (actor.is_staff or actor.is_superuser)
        if not verified_ok:
            raise PaymentError('This payment requires administrator approval.')

    if not verified_ok:
        payment.status = Payment.STATUS_FAILED
        payment.failure_reason = 'Verification failed'
        payment.verification_payload = payload
        payment.save(update_fields=['status', 'failure_reason', 'verification_payload', 'updated_at'])
        raise PaymentError('Payment verification failed.')

    if provider_transaction_id:
        payment.provider_transaction_id = provider_transaction_id
    if payload:
        payment.verification_payload = payload
    payment.save(update_fields=['provider_transaction_id', 'verification_payload', 'updated_at'])

    is_sandbox_demo = payment.provider == Payment.PROVIDER_SANDBOX and (
        settings.DEMO_MODE or payment.is_demo
    )
    payment, _tickets = approve_payment(
        payment_id=payment.id,
        actor=actor or payment.user,
        request=request,
        review_note=(
            'Auto-verified (sandbox/demo).'
            if is_sandbox_demo
            else 'Verified by administrator/provider confirmation.'
        ),
        allow_demo_sandbox=is_sandbox_demo,
    )
    return Payment.objects.get(pk=payment.id)