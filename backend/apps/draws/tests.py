from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from apps.products.models import Category, Product
from apps.campaigns.models import Campaign
from apps.tickets.models import Ticket
from apps.draws.services import (
    run_automatic_draw, evaluate_draw_readiness, DrawError,
    claim_winner, mark_prize_given,
)
from apps.draws.models import DrawRecord, Winner
from apps.notifications.models import Notification

User = get_user_model()


class DrawEngineTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(username='admin', email='a@a.com', password='Pass12345!')
        self.u1 = User.objects.create_user(username='u1', email='u1@e.com', password='Pass12345!')
        self.u2 = User.objects.create_user(username='u2', email='u2@e.com', password='Pass12345!')
        cat = Category.objects.create(name='Phones', slug='phones')
        prod = Product.objects.create(category=cat, name='Phone', slug='phone', retail_value=Decimal('1000'))
        self.campaign = Campaign.objects.create(
            product=prod, title='Test Campaign', slug='test-campaign',
            ticket_price=Decimal('10'), currency='ETB', max_tickets=10,
            status=Campaign.STATUS_ACTIVE, draw_trigger=Campaign.DRAW_TRIGGER_DEADLINE,
            is_paid=True, is_demo=True, closes_at=timezone.now() - timedelta(hours=1),
        )

    def _make_ticket(self, user, status=Ticket.STATUS_CONFIRMED, number=None):
        return Ticket.objects.create(
            campaign=self.campaign, user=user, status=status,
            price_amount=Decimal('10'), currency='ETB', is_demo=True,
            ticket_number=number or f"T{user.id}{Ticket.objects.count()+1}{status[:2].upper()}"
        )

    def test_draw_selects_confirmed_ticket_only(self):
        confirmed = self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        self._make_ticket(self.u2, Ticket.STATUS_RESERVED, number='RESERVED0001')
        self._make_ticket(self.u2, Ticket.STATUS_CANCELLED, number='CANCELLED001')

        draw, created = run_automatic_draw(campaign_id=self.campaign.id, actor=self.admin)
        self.assertTrue(created)
        self.assertEqual(draw.winning_ticket_id, confirmed.id)
        self.assertEqual(draw.eligible_tickets_count, 1)
        self.assertEqual(draw.winning_ticket_number, 'CONFIRMED001')

    def test_draw_record_is_immutable(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        draw, _ = run_automatic_draw(campaign_id=self.campaign.id, actor=self.admin)
        draw.winning_ticket_number = 'HACKED'
        with self.assertRaises(ValueError):
            draw.save()

    def test_no_duplicate_draw(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        draw1, created1 = run_automatic_draw(campaign_id=self.campaign.id, actor=self.admin)
        draw2, created2 = run_automatic_draw(campaign_id=self.campaign.id, actor=self.admin)
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(draw1.id, draw2.id)
        self.assertEqual(DrawRecord.objects.filter(campaign=self.campaign).count(), 1)

    def test_readiness_blocks_when_no_confirmed_tickets(self):
        ready, reasons, count = evaluate_draw_readiness(self.campaign)
        self.assertFalse(ready)
        self.assertEqual(count, 0)

    def test_auto_publish_publishes_and_notifies_winner(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')

        draw, created = run_automatic_draw(
            campaign_id=self.campaign.id, actor=None, auto_publish=True
        )

        self.assertTrue(created)
        self.assertEqual(draw.status, DrawRecord.STATUS_PUBLISHED)
        self.assertIsNotNone(draw.published_at)
        self.assertTrue(
            Notification.objects.filter(
                user=self.u1, type=Notification.TYPE_DRAW
            ).exists()
        )

    def test_generated_draw_stays_unpublished_without_auto_publish(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')

        draw, created = run_automatic_draw(
            campaign_id=self.campaign.id, actor=self.admin
        )

        self.assertTrue(created)
        self.assertEqual(draw.status, DrawRecord.STATUS_GENERATED)
        self.assertIsNone(draw.published_at)

    def test_winner_can_claim_published_prize(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        draw, _ = run_automatic_draw(
            campaign_id=self.campaign.id, actor=None, auto_publish=True
        )

        winner = claim_winner(winner_id=draw.winner.id, user=self.u1)

        self.assertIsNotNone(winner.claimed_at)
        self.assertEqual(winner.claim_status, Winner.CLAIM_CLAIMED)
        self.assertTrue(winner.is_claimed)

    def test_only_winner_can_claim_prize(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        draw, _ = run_automatic_draw(
            campaign_id=self.campaign.id, actor=None, auto_publish=True
        )

        with self.assertRaises(DrawError):
            claim_winner(winner_id=draw.winner.id, user=self.u2)

    def test_cannot_claim_before_result_published(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        draw, _ = run_automatic_draw(campaign_id=self.campaign.id, actor=self.admin)

        with self.assertRaises(DrawError):
            claim_winner(winner_id=draw.winner.id, user=self.u1)

    def test_admin_can_mark_prize_given(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        draw, _ = run_automatic_draw(
            campaign_id=self.campaign.id, actor=None, auto_publish=True
        )

        winner = mark_prize_given(winner_id=draw.winner.id, actor=self.admin)

        self.assertIsNotNone(winner.prize_given_at)
        self.assertEqual(winner.claim_status, Winner.CLAIM_PRIZE_DELIVERED)
        self.assertTrue(winner.is_prize_given)

    def test_non_staff_cannot_mark_prize_given(self):
        self._make_ticket(self.u1, Ticket.STATUS_CONFIRMED, number='CONFIRMED001')
        draw, _ = run_automatic_draw(
            campaign_id=self.campaign.id, actor=None, auto_publish=True
        )

        with self.assertRaises(DrawError):
            mark_prize_given(winner_id=draw.winner.id, actor=self.u1)
