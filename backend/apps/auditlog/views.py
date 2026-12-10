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
        today = now.date()
        last_7 = now - timezone.timedelta(days=7)
        last_30 = now - timezone.timedelta(days=30)

        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        new_users_30d = User.objects.filter(date_joined__gte=last_30).count()

        campaigns = Campaign.objects.all()
        tickets = Ticket.objects.all()
        payments = Payment.objects.all()

        stats = {
            'users': {
                'total': total_users,
                'active': active_users,
                'new_30d': new_users_30d,
            },
            'campaigns': {
                'total': campaigns.count(),
                'active': campaigns.filter(status__in=[Campaign.STATUS_PUBLISHED, Campaign.STATUS_ACTIVE]).count(),
                'upcoming': campaigns.filter(status__in=[Campaign.STATUS_PUBLISHED], starts_at__gt=now).count(),
                'completed': campaigns.filter(status=Campaign.STATUS_COMPLETED).count(),
                'draft': campaigns.filter(status=Campaign.STATUS_DRAFT).count(),
            },
            'tickets': {
                'total': tickets.count(),
                'confirmed': tickets.filter(status=Ticket.STATUS_CONFIRMED).count(),
                'reserved': tickets.filter(status=Ticket.STATUS_RESERVED).count(),
                'cancelled': tickets.filter(status=Ticket.STATUS_CANCELLED).count(),
            },
            'payments': {
                'total': payments.count(),
                'verified': payments.filter(status__in=[Payment.STATUS_VERIFIED, Payment.STATUS_APPROVED]).count(),
                'approved': payments.filter(status=Payment.STATUS_APPROVED).count(),
                'rejected': payments.filter(status=Payment.STATUS_REJECTED).count(),
                'pending': payments.filter(status__in=[Payment.STATUS_INITIATED, Payment.STATUS_PENDING]).count(),
                'failed': payments.filter(status=Payment.STATUS_FAILED).count(),
                'refunded': payments.filter(status=Payment.STATUS_REFUNDED).count(),
                'total_revenue': payments.filter(status__in=[Payment.STATUS_VERIFIED, Payment.STATUS_APPROVED]).aggregate(s=Sum('amount'))['s'] or 0,
                'revenue_30d': payments.filter(status__in=[Payment.STATUS_VERIFIED, Payment.STATUS_APPROVED], verified_at__gte=last_30).aggregate(s=Sum('amount'))['s'] or 0,
            },
            'products': {
                'total': Product.objects.count(),
                'active': Product.objects.filter(is_active=True).count(),
            },
            'winners': {
                'total': Winner.objects.count(),
                'pending_claims': Winner.objects.filter(claim_status='pending').count(),
            },
            'recent': {
                'tickets_7d': tickets.filter(created_at__gte=last_7).count(),
                'payments_7d': payments.filter(created_at__gte=last_7).count(),
            }
        }
        return Response(stats)


class AuditLogListView(generics.ListAPIView):
    permission_classes = [permissions.IsAdminUser]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related('actor').all()
    filterset_fields = ['action', 'target_type', 'actor']
    search_fields = ['action', 'message', 'target_type', 'target_id', 'actor__username']

