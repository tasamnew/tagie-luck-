from django.db.models import Sum, Count, Q
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, generics

from django.contrib.auth import get_user_model
from apps.campaigns.models import Campaign
from apps.tickets.models import Ticket
from apps.payments.models import Payment
from apps.products.models import Product
from apps.draws.models import Winner
from .models import AuditLog
from rest_framework import serializers

User = get_user_model()


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source='actor.username', read_only=True)
    class Meta:
        model = AuditLog
        fields = ['id', 'created_at', 'actor', 'actor_name', 'action', 'target_type', 'target_id', 'message', 'ip_address', 'metadata']


class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        now = timezone.now()
        last_7 = now - timezone.timedelta(days=7)
        last_30 = now - timezone.timedelta(days=30)

        # Aggregate each table in a single query. Previously this endpoint ran
        # ~30 separate COUNT/SUM queries, which is slow when the database is
        # remote (Supabase). Conditional aggregation keeps it to one query per
        # model.
        user_stats = User.objects.aggregate(
            total=Count('id'),
            active=Count('id', filter=Q(is_active=True)),
            new_30d=Count('id', filter=Q(date_joined__gte=last_30)),
        )

        campaign_stats = Campaign.objects.aggregate(
            total=Count('id'),
            active=Count('id', filter=Q(status__in=[
                Campaign.STATUS_PUBLISHED, Campaign.STATUS_ACTIVE,
            ])),
            upcoming=Count('id', filter=Q(
                status=Campaign.STATUS_PUBLISHED, starts_at__gt=now,
            )),
            completed=Count('id', filter=Q(status=Campaign.STATUS_COMPLETED)),
            draft=Count('id', filter=Q(status=Campaign.STATUS_DRAFT)),
        )

        ticket_stats = Ticket.objects.aggregate(
            total=Count('id'),
            confirmed=Count('id', filter=Q(status=Ticket.STATUS_CONFIRMED)),
            reserved=Count('id', filter=Q(status=Ticket.STATUS_RESERVED)),
            cancelled=Count('id', filter=Q(status=Ticket.STATUS_CANCELLED)),
            last_7d=Count('id', filter=Q(created_at__gte=last_7)),
        )

        verified_statuses = [Payment.STATUS_VERIFIED, Payment.STATUS_APPROVED]
        payment_stats = Payment.objects.aggregate(
            total=Count('id'),
            verified=Count('id', filter=Q(status__in=verified_statuses)),
            approved=Count('id', filter=Q(status=Payment.STATUS_APPROVED)),
            rejected=Count('id', filter=Q(status=Payment.STATUS_REJECTED)),
            pending=Count('id', filter=Q(status__in=[
                Payment.STATUS_INITIATED, Payment.STATUS_PENDING,
            ])),
            failed=Count('id', filter=Q(status=Payment.STATUS_FAILED)),
            refunded=Count('id', filter=Q(status=Payment.STATUS_REFUNDED)),
            total_revenue=Sum('amount', filter=Q(status__in=verified_statuses)),
            revenue_30d=Sum('amount', filter=Q(
                status__in=verified_statuses, verified_at__gte=last_30,
            )),
            last_7d=Count('id', filter=Q(created_at__gte=last_7)),
        )

        product_stats = Product.objects.aggregate(
            total=Count('id'),
            active=Count('id', filter=Q(is_active=True)),
        )

        winner_stats = Winner.objects.aggregate(
            total=Count('id'),
            pending_claims=Count('id', filter=Q(claim_status='pending')),
        )

        stats = {
            'users': user_stats,
            'campaigns': campaign_stats,
            'tickets': {
                'total': ticket_stats['total'],
                'confirmed': ticket_stats['confirmed'],
                'reserved': ticket_stats['reserved'],
                'cancelled': ticket_stats['cancelled'],
            },
            'payments': {
                'total': payment_stats['total'],
                'verified': payment_stats['verified'],
                'approved': payment_stats['approved'],
                'rejected': payment_stats['rejected'],
                'pending': payment_stats['pending'],
                'failed': payment_stats['failed'],
                'refunded': payment_stats['refunded'],
                'total_revenue': payment_stats['total_revenue'] or 0,
                'revenue_30d': payment_stats['revenue_30d'] or 0,
            },
            'products': product_stats,
            'winners': winner_stats,
            'recent': {
                'tickets_7d': ticket_stats['last_7d'],
                'payments_7d': payment_stats['last_7d'],
            },
        }
        return Response(stats)


class AuditLogListView(generics.ListAPIView):
    permission_classes = [permissions.IsAdminUser]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related('actor').all()
    filterset_fields = ['action', 'target_type', 'actor']
    search_fields = ['action', 'message', 'target_type', 'target_id', 'actor__username']

