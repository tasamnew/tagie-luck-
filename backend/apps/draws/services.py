import hashlib
import secrets
from django.db import transaction
from django.utils import timezone
from django.conf import settings

from apps.campaigns.models import Campaign, CampaignStatusHistory
from apps.tickets.models import Ticket
from apps.draws.models import DrawRecord, Winner
from apps.notifications.models import Notification
from apps.auditlog.utils import log_action


class DrawError(Exception):
    pass


def _snapshot_hash(ticket_numbers):
    """Hash the ordered eligible ticket list for auditability."""
    payload = '\n'.join(ticket_numbers).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


def evaluate_draw_readiness(campaign):
    """Return (ready: bool, reasons: list[str], eligible_count: int)."""
    reasons = []
    now = timezone.now()
    if campaign.status in {Campaign.STATUS_CANCELLED}:
        reasons.append('Campaign is cancelled.')
    if campaign.status == Campaign.STATUS_COMPLETED:
        reasons.append('Campaign is already completed.')
    if campaign.status == Campaign.STATUS_PAUSED:
        reasons.append('Campaign is paused (emergency stop may be active).')
    if campaign.is_paid and not campaign.is_demo and settings.REQUIRE_LEGAL_AUTH_FOR_PAID_CAMPAIGNS:
        if not campaign.legal_authorization_verified:
            reasons.append('Legal authorization is not verified.')
        if not campaign.authorization_id:
            reasons.append('No authorization record linked.')

    # Trigger rules
    eligible_qs = Ticket.objects.filter(campaign=campaign, status=Ticket.STATUS_CONFIRMED)
    eligible_count = eligible_qs.count()

    if campaign.draw_trigger == Campaign.DRAW_TRIGGER_SOLD_OUT:
        if eligible_count < campaign.max_tickets:
            reasons.append('Not all tickets are sold/confirmed yet.')
    elif campaign.draw_trigger == Campaign.DRAW_TRIGGER_DEADLINE:
        if not campaign.closes_at:
            reasons.append('Campaign closing time is not set.')
        elif now < campaign.closes_at:
            reasons.append('Campaign closing time has not been reached.')
    elif campaign.draw_trigger == Campaign.DRAW_TRIGGER_MANUAL_REVIEW:
        # manual review still requires no blocking issues; admin triggers
        pass

    # basic integrity checks
    if eligible_count <= 0:
        reasons.append('No eligible confirmed tickets.')
    # unresolved pending payments for this campaign? block if any pending/initiated
    from apps.payments.models import Payment
    unresolved = Payment.objects.filter(
        campaign=campaign, status__in=[Payment.STATUS_INITIATED, Payment.STATUS_PENDING]
    ).exists()
    if unresolved:
        reasons.append('There are unresolved pending payments.')

    return (len(reasons) == 0, reasons, eligible_count)


def notify_draw_result(draw, request=None):
    """Notify the winner privately and opted-in users about a completed draw."""
    winner = draw.winner
    Notification.objects.create(
        user=winner.user,
        type=Notification.TYPE_DRAW,
        title='Congratulations! You won a TAGIE LUCK draw',
        message=(
            f'You won the campaign "{draw.campaign.title}" with ticket '
            f'{draw.winning_ticket_number}. Please contact support to arrange prize delivery.'
        ),
        link=f'/campaigns/{draw.campaign.slug}',
        metadata={'campaign_id': draw.campaign_id, 'ticket_number': draw.winning_ticket_number},
    )

    from django.contrib.auth import get_user_model

    User = get_user_model()
    opted_in = User.objects.filter(
        notify_campaign_updates=True, is_active=True
    ).exclude(id=winner.user_id)[:500]
    Notification.objects.bulk_create([
        Notification(
            user=u,
            type=Notification.TYPE_DRAW,
            title=f'Draw completed: {draw.campaign.title}',
            message=(
                f'The draw for "{draw.campaign.title}" has been completed. '
                f'Winner: {winner.public_display_name}.'
            ),
            link=f'/campaigns/{draw.campaign.slug}',
            metadata={'campaign_id': draw.campaign_id},
        )
        for u in opted_in
    ])


@transaction.atomic
def run_automatic_draw(*, campaign_id, actor=None, request=None, force=False, auto_publish=False):
    """
    Securely select a winner. The winner is selected here (server-side) before any animation.
    The draw record is immutable once created.
    """
    campaign = Campaign.objects.select_for_update().get(pk=campaign_id)

    # Idempotency / no duplicate winner
    if hasattr(campaign, 'draw_record'):
        return campaign.draw_record, False

    if campaign.status == Campaign.STATUS_PAUSED and not force:
        raise DrawError('Campaign is paused. Emergency stop is active.')

    ready, reasons, eligible_count = evaluate_draw_readiness(campaign)
    if not ready and not force:
        raise DrawError('Draw is not ready: ' + ' '.join(reasons))
    if eligible_count <= 0:
        raise DrawError('No eligible tickets available for draw.')

    # Lock campaign from new entries
    old_status = campaign.status
    campaign.status = Campaign.STATUS_CLOSED
    campaign.save(update_fields=['status', 'updated_at'])
    CampaignStatusHistory.objects.create(
        campaign=campaign, from_status=old_status, to_status=campaign.status,
        reason='Locked for draw.', changed_by=actor
    )

    # Build eligible list (confirmed only). Exclude refunded/cancelled by status.
    eligible_tickets = list(
        Ticket.objects.select_for_update()
        .filter(campaign=campaign, status=Ticket.STATUS_CONFIRMED)
        .select_related('user')
        .order_by('id')
    )
    if not eligible_tickets:
        raise DrawError('No eligible confirmed tickets found.')

    ticket_numbers = [t.ticket_number for t in eligible_tickets]
    snapshot_hash = _snapshot_hash(ticket_numbers)

    # Cryptographically secure random selection
    rng = secrets.SystemRandom()
    winning_ticket = rng.choice(eligible_tickets)

    # Verifiable/audit metadata (commit-reveal style)
    reveal_seed = secrets.token_hex(32)
    public_seed_hash = hashlib.sha256(reveal_seed.encode('utf-8')).hexdigest()

    draw = DrawRecord.objects.create(
        campaign=campaign,
        eligible_tickets_count=len(eligible_tickets),
        winning_ticket=winning_ticket,
        winning_ticket_number=winning_ticket.ticket_number,
        winner_user=winning_ticket.user,
        selection_method='secrets.SystemRandom.choice over verified eligible ticket list',
        selected_at=timezone.now(),
        selected_by_system=(actor is None),
        triggered_by=actor,
        eligibility_snapshot_hash=snapshot_hash,
        public_seed_hash=public_seed_hash,
        reveal_seed=reveal_seed,
        notes='Automatic secure draw. Winner selected before animation reveal.',
        status=DrawRecord.STATUS_GENERATED,
    )

    winner = Winner.objects.create(
        draw_record=draw,
        campaign=campaign,
        user=winning_ticket.user,
        ticket=winning_ticket,
        public_display_name=winning_ticket.user.public_display_name,
        claim_status=Winner.CLAIM_PENDING,
    )

    # Mark campaign completed (result generated; publish is separate step)
    campaign.status = Campaign.STATUS_COMPLETED
    campaign.completed_at = timezone.now()
    campaign.save(update_fields=['status', 'completed_at', 'updated_at'])
    CampaignStatusHistory.objects.create(
        campaign=campaign, from_status=Campaign.STATUS_CLOSED, to_status=campaign.status,
        reason='Draw generated and campaign completed.', changed_by=actor
    )

    log_action(
        actor=actor, action='draw.generated', target=draw, request=request,
        message=f'Draw generated for campaign {campaign.id}.',
        metadata={
            'campaign_id': campaign.id,
            'eligible_tickets_count': len(eligible_tickets),
            'snapshot_hash': snapshot_hash,
            'public_seed_hash': public_seed_hash,
            'winning_ticket_number': winning_ticket.ticket_number,
        },
    )
    log_action(
        actor=actor, action='winner.created', target=winner, request=request,
        message=f'Winner record created for campaign {campaign.id}.',
        metadata={'campaign_id': campaign.id, 'winner_user_id': winning_ticket.user_id},
    )

    if auto_publish:
        # Sold-out/deadline automation announces the result immediately.
        draw.status = DrawRecord.STATUS_PUBLISHED
        draw.published_at = timezone.now()
        draw.published_by = actor
        draw.save(update_fields=['status', 'published_at', 'published_by', 'updated_at'])
        log_action(
            actor=actor, action='draw.published', target=draw, request=request,
            message=f'Draw auto-published for campaign {campaign.id}.',
            metadata={
                'campaign_id': campaign.id,
                'winning_ticket_number': winning_ticket.ticket_number,
                'auto_published': True,
            },
        )

    notify_draw_result(draw, request=request)

    return draw, True


@transaction.atomic
def publish_draw(*, campaign_id, actor, request=None):
    campaign = Campaign.objects.select_for_update().get(pk=campaign_id)
    if not hasattr(campaign, 'draw_record'):
        raise DrawError('No draw record exists.')
    draw = DrawRecord.objects.select_for_update().get(pk=campaign.draw_record.pk)
    if draw.status == DrawRecord.STATUS_PUBLISHED:
        return draw
    if draw.status == DrawRecord.STATUS_VOIDED:
        raise DrawError('Voided draw cannot be published.')
    draw.status = DrawRecord.STATUS_PUBLISHED
    draw.published_at = timezone.now()
    draw.published_by = actor
    draw.save(update_fields=['status', 'published_at', 'published_by', 'updated_at'])
    log_action(actor=actor, action='draw.published', target=draw, request=request,
               message=f'Draw published for campaign {campaign.id}.',
               metadata={'campaign_id': campaign.id})
    return draw


@transaction.atomic
def claim_winner(*, winner_id, user, request=None):
    """Winner confirms they want to claim their prize."""
    winner = (
        Winner.objects.select_for_update()
        .select_related('campaign', 'draw_record', 'user')
        .get(pk=winner_id)
    )
    if user is None or winner.user_id != user.id:
        raise DrawError('You can only claim your own prize.')
    if winner.draw_record.status != DrawRecord.STATUS_PUBLISHED:
        raise DrawError('The draw result has not been published yet.')
    if winner.claimed_at:
        return winner  # idempotent

    winner.claimed_at = timezone.now()
    if winner.claim_status in {Winner.CLAIM_PENDING, Winner.CLAIM_CONTACTED}:
        winner.claim_status = Winner.CLAIM_CLAIMED
    winner.save(update_fields=['claimed_at', 'claim_status', 'updated_at'])

    log_action(
        actor=user, action='winner.claimed', target=winner, request=request,
        message=f'Winner claimed prize for campaign {winner.campaign_id}.',
        metadata={'campaign_id': winner.campaign_id, 'winner_id': winner.id},
    )
    return winner


@transaction.atomic
def mark_prize_given(*, winner_id, actor, request=None):
    """Admin marks the prize as handed over to the winner."""
    if not (actor and (actor.is_staff or actor.is_superuser)):
        raise DrawError('Only administrators can mark a prize as given.')

    winner = (
        Winner.objects.select_for_update()
        .select_related('campaign', 'draw_record', 'user')
        .get(pk=winner_id)
    )
    if winner.prize_given_at:
        return winner  # idempotent

    now = timezone.now()
    winner.prize_given_at = now
    winner.delivered_at = winner.delivered_at or now
    winner.claim_status = Winner.CLAIM_PRIZE_DELIVERED
    winner.save(update_fields=['prize_given_at', 'delivered_at', 'claim_status', 'updated_at'])

    log_action(
        actor=actor, action='winner.prize_given', target=winner, request=request,
        message=f'Prize marked as given for campaign {winner.campaign_id}.',
        metadata={'campaign_id': winner.campaign_id, 'winner_id': winner.id},
    )
    Notification.objects.create(
        user=winner.user,
        type=Notification.TYPE_DRAW,
        title='Your prize has been marked as given',
        message=(
            f'The prize for "{winner.campaign.title}" has been marked as given. '
            'If you have not received it, please contact support.'
        ),
        link=f'/campaigns/{winner.campaign.slug}',
        metadata={'campaign_id': winner.campaign_id, 'winner_id': winner.id},
    )
    return winner
