from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.products.models import Category, Product

from .models import Campaign

User = get_user_model()


class CampaignFixtureMixin:
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser(
            username='campaign-admin',
            email='campaign-admin@example.com',
            password='Pass12345!',
        )
        self.category = Category.objects.create(name='Phones', slug='phones')
        self.product = Product.objects.create(
            category=self.category,
            name='Phone',
            slug='phone',
            retail_value=Decimal('1000.00'),
        )
        self.now = timezone.now()

    def make_campaign(self, slug, status=Campaign.STATUS_ACTIVE, **overrides):
        values = {
            'product': self.product,
            'title': slug.replace('-', ' ').title(),
            'slug': slug,
            'ticket_price': Decimal('10.00'),
            'currency': 'ETB',
            'max_tickets': 10,
            'status': status,
            'is_paid': True,
            'is_demo': False,
            'starts_at': self.now - timedelta(hours=1),
            'closes_at': self.now + timedelta(days=1),
        }
        values.update(overrides)
        return Campaign.objects.create(**values)


class CampaignVisibilityTests(CampaignFixtureMixin, TestCase):
    def test_public_list_includes_active_admin_campaign_without_published_at(self):
        campaign = self.make_campaign('active-admin-campaign')
        self.assertIsNone(campaign.published_at)

        res = self.client.get('/api/campaigns/')
        self.assertEqual(res.status_code, 200)
        slugs = {row['slug'] for row in res.data['results']}
        self.assertIn('active-admin-campaign', slugs)

    def test_public_list_excludes_drafts_and_pending_authorization(self):
        self.make_campaign('draft-campaign', Campaign.STATUS_DRAFT)
        self.make_campaign('pending-campaign', Campaign.STATUS_PENDING_AUTH)
        self.make_campaign('published-campaign', Campaign.STATUS_PUBLISHED)
        self.make_campaign('completed-campaign', Campaign.STATUS_COMPLETED)

        res = self.client.get('/api/campaigns/')
        self.assertEqual(res.status_code, 200)
        slugs = {row['slug'] for row in res.data['results']}
        self.assertIn('published-campaign', slugs)
        self.assertIn('completed-campaign', slugs)
        self.assertNotIn('draft-campaign', slugs)
        self.assertNotIn('pending-campaign', slugs)

    def test_staff_can_see_draft_campaigns(self):
        self.make_campaign('draft-admin-only', Campaign.STATUS_DRAFT)
        self.client.force_authenticate(self.admin)

        res = self.client.get('/api/campaigns/')
        self.assertEqual(res.status_code, 200)
        slugs = {row['slug'] for row in res.data['results']}
        self.assertIn('draft-admin-only', slugs)

    def test_detail_exposes_blank_draw_date_as_null(self):
        campaign = self.make_campaign('no-draw-date')
        res = self.client.get(f'/api/campaigns/{campaign.slug}/')
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.data['draw_date'])
        self.assertFalse(res.data['is_sold_out'])


class CampaignAvailabilityTests(CampaignFixtureMixin, TestCase):
    def test_active_campaign_inside_window_is_open(self):
        campaign = self.make_campaign('open-campaign', Campaign.STATUS_ACTIVE)
        self.assertTrue(campaign.is_open_for_entries)

    def test_published_campaign_inside_window_is_open(self):
        campaign = self.make_campaign('published-open', Campaign.STATUS_PUBLISHED)
        self.assertTrue(campaign.is_open_for_entries)

    def test_non_entry_statuses_are_closed(self):
        for status in (
            Campaign.STATUS_DRAFT,
            Campaign.STATUS_PENDING_AUTH,
            Campaign.STATUS_PAUSED,
            Campaign.STATUS_CLOSED,
            Campaign.STATUS_DRAW_READY,
            Campaign.STATUS_COMPLETED,
            Campaign.STATUS_CANCELLED,
        ):
            campaign = self.make_campaign(f'closed-{status}', status)
            self.assertFalse(campaign.is_open_for_entries, status)

    def test_future_start_date_is_closed(self):
        campaign = self.make_campaign(
            'future-start',
            starts_at=self.now + timedelta(hours=1),
        )
        self.assertFalse(campaign.is_open_for_entries)

    def test_past_close_date_is_closed(self):
        campaign = self.make_campaign(
            'past-close',
            closes_at=self.now - timedelta(minutes=1),
        )
        self.assertFalse(campaign.is_open_for_entries)

    def test_sold_out_campaign_is_closed(self):
        campaign = self.make_campaign(
            'sold-out',
            max_tickets=5,
            tickets_sold_count=5,
        )
        self.assertTrue(campaign.is_sold_out)
        self.assertFalse(campaign.is_open_for_entries)

    def test_zero_max_tickets_is_treated_as_sold_out(self):
        campaign = self.make_campaign(
            'zero-capacity',
            max_tickets=0,
            tickets_sold_count=0,
        )
        self.assertTrue(campaign.is_sold_out)
        self.assertFalse(campaign.is_open_for_entries)
