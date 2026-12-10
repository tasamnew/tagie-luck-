from django.test import TestCase
from django.contrib.auth import get_user_model
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta

from apps.products.models import Category, Product
from apps.campaigns.models import Campaign
from apps.payments.services import initiate_payment, verify_payment, PaymentError, create_payment_request, approve_payment, reject_payment
from apps.payments.models import Payment, PaymentMethod
from apps.tickets.models import Ticket
from apps.draws.models import DrawRecord
from django.core.files.uploadedfile import SimpleUploadedFile

User = get_user_model()


class PaymentTicketTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='u1', email='u1@e.com', password='Pass12345!')
        self.admin = User.objects.create_superuser(username='admin1', email='admin1@e.com', password='Pass12345!')
        cat = Category.objects.create(name='Phones', slug='phones')
        prod = Product.objects.create(category=cat, name='Phone', slug='phone', retail_value=Decimal('1000'))
        self.campaign = Campaign.objects.create(
            product=prod, title='Test Campaign', slug='test-campaign',
            ticket_price=Decimal('10'), currency='ETB', max_tickets=2,
            status=Campaign.STATUS_ACTIVE, draw_trigger=Campaign.DRAW_TRIGGER_DEADLINE,
            is_paid=True, is_demo=True, closes_at=timezone.now() + timedelta(days=2),
        )
        self.method = PaymentMethod.objects.create(
            name='Telebirr', provider_type='telebirr', account_holder_name='TAGIE LUCK',
            account_number='0911000000', instructions='Pay and upload screenshot', is_active=True
        )

    def test_sandbox_payment_confirms_ticket_after_verification(self):
        payment, created = initiate_payment(user=self.user, campaign_id=self.campaign.id, provider=Payment.PROVIDER_SANDBOX)
        self.assertTrue(created)
        self.assertEqual(payment.status, Payment.STATUS_PENDING)
        # No ticket should be issued before approval/verification
        self.assertIsNone(payment.ticket_id)
        self.assertEqual(Ticket.objects.filter(source_payment=payment, status=Ticket.STATUS_CONFIRMED).count(), 0)

        verified = verify_payment(payment_id=payment.id, provider_transaction_id='SBX-1', actor=self.user)
        verified.refresh_from_db()
        self.assertIn(verified.status, [Payment.STATUS_VERIFIED, Payment.STATUS_APPROVED])
        self.assertEqual(Ticket.objects.filter(source_payment=verified, status=Ticket.STATUS_CONFIRMED).count(), 1)
        t = Ticket.objects.get(source_payment=verified)
        self.assertEqual(t.status, Ticket.STATUS_CONFIRMED)
        self.assertIsNotNone(t.ticket_number)

    def test_verify_is_idempotent(self):
        payment, _ = initiate_payment(user=self.user, campaign_id=self.campaign.id, provider=Payment.PROVIDER_SANDBOX)
        v1 = verify_payment(payment_id=payment.id, provider_transaction_id='SBX-1', actor=self.user)
        v2 = verify_payment(payment_id=payment.id, provider_transaction_id='SBX-1', actor=self.user)
        self.assertEqual(v1.id, v2.id)
        self.assertEqual(Ticket.objects.filter(campaign=self.campaign, status=Ticket.STATUS_CONFIRMED).count(), 1)

    def test_cannot_buy_when_sold_out(self):
        for i in range(2):
            u = User.objects.create_user(username=f'u{i+2}', email=f'u{i+2}@e.com', password='Pass12345!')
            p, _ = initiate_payment(user=u, campaign_id=self.campaign.id, provider=Payment.PROVIDER_SANDBOX)
            verify_payment(payment_id=p.id, provider_transaction_id=f'SBX-{i}', actor=u)
        with self.assertRaises(PaymentError):
            initiate_payment(user=self.user, campaign_id=self.campaign.id, provider=Payment.PROVIDER_SANDBOX)

    def test_manual_proof_requires_admin_approval_and_issues_tickets(self):
        proof = SimpleUploadedFile('receipt.jpg', b'fake-image-bytes', content_type='image/jpeg')
        payment = create_payment_request(
            user=self.user, campaign_id=self.campaign.id, payment_method_id=self.method.id,
            quantity=2, customer_transaction_reference='TX123', proof_image=proof
        )
        self.assertEqual(payment.status, Payment.STATUS_PENDING)
        self.assertEqual(Ticket.objects.filter(source_payment=payment).count(), 0)

        approved, tickets = approve_payment(payment_id=payment.id, actor=self.admin, review_note='Verified')
        self.assertEqual(approved.status, Payment.STATUS_APPROVED)
        self.assertEqual(len(tickets), 2)
        self.assertEqual(Ticket.objects.filter(source_payment=payment, status=Ticket.STATUS_CONFIRMED).count(), 2)
        # no duplicate approval
        approved2, tickets2 = approve_payment(payment_id=payment.id, actor=self.admin)
        self.assertEqual(len(tickets2), 0)
        self.assertEqual(Ticket.objects.filter(source_payment=payment, status=Ticket.STATUS_CONFIRMED).count(), 2)

    def test_sold_out_approval_auto_publishes_winner(self):
        campaign = Campaign.objects.create(
            product=self.campaign.product,
            title='Sold Out Campaign',
            slug='sold-out-campaign',
            ticket_price=Decimal('10'),
            currency='ETB',
            max_tickets=1,
            status=Campaign.STATUS_ACTIVE,
            draw_trigger=Campaign.DRAW_TRIGGER_SOLD_OUT,
            is_paid=True,
            is_demo=True,
        )
        payment, _ = initiate_payment(
            user=self.user,
            campaign_id=campaign.id,
            provider=Payment.PROVIDER_SANDBOX,
        )

        approved, tickets = approve_payment(payment_id=payment.id, actor=self.admin)

        self.assertEqual(approved.status, Payment.STATUS_APPROVED)
        self.assertEqual(len(tickets), 1)
        draw = DrawRecord.objects.get(campaign=campaign)
        self.assertEqual(draw.status, DrawRecord.STATUS_PUBLISHED)
        self.assertIsNotNone(draw.published_at)

    def test_approve_payment_without_payment_method(self):
        # Regression: Payment.payment_method is nullable. Approving such a
        # payment must not lock a LEFT OUTER JOIN (PostgreSQL raises
        # "FOR UPDATE cannot be applied to the nullable side of an outer join").
        payment = Payment.objects.create(
            user=self.user,
            campaign=self.campaign,
            payment_method=None,
            provider=Payment.PROVIDER_MANUAL,
            amount=Decimal('10'),
            currency='ETB',
            quantity=1,
            status=Payment.STATUS_PENDING,
            transaction_reference='PR-NO-METHOD',
            idempotency_key='idem-no-method',
            is_demo=True,
        )

        approved, tickets = approve_payment(payment_id=payment.id, actor=self.admin)

        self.assertEqual(approved.status, Payment.STATUS_APPROVED)
        self.assertEqual(len(tickets), 1)
        self.assertEqual(
            Ticket.objects.filter(source_payment=payment, status=Ticket.STATUS_CONFIRMED).count(),
            1,
        )

    def test_reject_requires_reason_and_no_ticket(self):
        proof = SimpleUploadedFile('receipt.jpg', b'fake-image-bytes', content_type='image/jpeg')
        payment = create_payment_request(
            user=self.user, campaign_id=self.campaign.id, payment_method_id=self.method.id,
            quantity=1, customer_transaction_reference='TX999', proof_image=proof
        )
        with self.assertRaises(PaymentError):
            reject_payment(payment_id=payment.id, actor=self.admin, reason='')
        rejected = reject_payment(payment_id=payment.id, actor=self.admin, reason='Transaction not found')
        self.assertEqual(rejected.status, Payment.STATUS_REJECTED)
        self.assertEqual(Ticket.objects.filter(source_payment=payment).count(), 0)

    def test_manual_proof_blocked_for_unauthorized_real_paid_campaign(self):
        # Real paid campaigns without verified legal authorization must not
        # accept manual payment proofs, mirroring the sandbox flow guard.
        self.campaign.is_demo = False
        self.campaign.legal_authorization_verified = False
        self.campaign.save(update_fields=['is_demo', 'legal_authorization_verified'])

        proof = SimpleUploadedFile('receipt.jpg', b'fake-image-bytes', content_type='image/jpeg')
        with self.assertRaises(PaymentError):
            create_payment_request(
                user=self.user, campaign_id=self.campaign.id,
                payment_method_id=self.method.id, quantity=1,
                customer_transaction_reference='TX-REAL', proof_image=proof
            )
