from django.utils import timezone
from rest_framework import viewsets, permissions, decorators, response, status, filters
from django_filters.rest_framework import DjangoFilterBackend
from common.permissions import IsAdminOrReadOnly
from common.caching import AnonymousListCacheMixin
from apps.auditlog.utils import log_action
from .models import Campaign, CampaignStatusHistory
from .serializers import CampaignSerializer, CampaignWriteSerializer


class CampaignViewSet(AnonymousListCacheMixin, viewsets.ModelViewSet):
    cache_prefix = 'campaigns'
    queryset = Campaign.objects.select_related(
        'product', 'product__category', 'authorization', 'draw_record', 'draw_record__winner'
    ).prefetch_related('rules', 'product__images').all()
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter, DjangoFilterBackend, filters.OrderingFilter]
    search_fields = ['title', 'description', 'product__name', 'product__brand']
    filterset_fields = ['status', 'is_demo', 'is_paid', 'product', 'product__category__slug']
    ordering_fields = ['created_at', 'starts_at', 'closes_at', 'ticket_price']
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return CampaignWriteSerializer
        return CampaignSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        # Staff can see every status (drafts, pending authorization, etc.).
        # Public visitors only see campaigns that are meant to be public.
        if not (self.request.user.is_authenticated and self.request.user.is_staff):
            qs = qs.filter(status__in=Campaign.PUBLICLY_VISIBLE_STATUSES)
        return qs

    def perform_create(self, serializer):
        campaign = serializer.save(created_by=self.request.user)
        CampaignStatusHistory.objects.create(campaign=campaign, from_status='', to_status=campaign.status, changed_by=self.request.user, reason='Campaign created')
        log_action(actor=self.request.user, action='campaign.created', target=campaign, request=self.request)

    def perform_update(self, serializer):
        old = self.get_object()
        old_status = old.status
        campaign = serializer.save()
        if old_status != campaign.status:
            CampaignStatusHistory.objects.create(
                campaign=campaign, from_status=old_status, to_status=campaign.status,
                changed_by=self.request.user, reason=self.request.data.get('status_reason', '')
            )
            if campaign.status == Campaign.STATUS_PUBLISHED and not campaign.published_at:
                campaign.published_at = timezone.now()
                campaign.save(update_fields=['published_at'])
        log_action(actor=self.request.user, action='campaign.updated', target=campaign, request=self.request,
                   metadata={'from_status': old_status, 'to_status': campaign.status})

    @decorators.action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def publish(self, request, slug=None):
        campaign = self.get_object()
        serializer = CampaignWriteSerializer(campaign, data={'status': Campaign.STATUS_PUBLISHED}, partial=True)
        serializer.is_valid(raise_exception=True)
        old = campaign.status
        campaign.status = Campaign.STATUS_PUBLISHED
        campaign.published_at = campaign.published_at or timezone.now()
        campaign.save(update_fields=['status', 'published_at', 'updated_at'])
        CampaignStatusHistory.objects.create(campaign=campaign, from_status=old, to_status=campaign.status, changed_by=request.user, reason='Published by admin')
        log_action(actor=request.user, action='campaign.published', target=campaign, request=request)
        return response.Response(CampaignSerializer(campaign, context={'request': request}).data)

    @decorators.action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def pause(self, request, slug=None):
        campaign = self.get_object()
        old = campaign.status
        campaign.status = Campaign.STATUS_PAUSED
        campaign.save(update_fields=['status', 'updated_at'])
        CampaignStatusHistory.objects.create(campaign=campaign, from_status=old, to_status=campaign.status, changed_by=request.user, reason=request.data.get('reason', 'Paused by admin'))
        log_action(actor=request.user, action='campaign.paused', target=campaign, request=request)
        return response.Response({'detail': 'Campaign paused.'})

    @decorators.action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def cancel(self, request, slug=None):
        campaign = self.get_object()
        old = campaign.status
        campaign.status = Campaign.STATUS_CANCELLED
        campaign.save(update_fields=['status', 'updated_at'])
        CampaignStatusHistory.objects.create(campaign=campaign, from_status=old, to_status=campaign.status, changed_by=request.user, reason=request.data.get('reason', 'Cancelled by admin'))
        log_action(actor=request.user, action='campaign.cancelled', target=campaign, request=request)
        return response.Response({'detail': 'Campaign cancelled.'})

    @decorators.action(detail=True, methods=['get'], permission_classes=[permissions.AllowAny])
    def public_stats(self, request, slug=None):
        campaign = self.get_object()
        return response.Response({
            'id': campaign.id,
            'slug': campaign.slug,
            'status': campaign.status,
            'max_tickets': campaign.max_tickets,
            'tickets_sold_count': campaign.tickets_sold_count,
            'remaining_tickets': campaign.remaining_tickets,
            'progress_percent': campaign.progress_percent,
            'is_open_for_entries': campaign.is_open_for_entries,
            'closes_at': campaign.closes_at,
            'draw_date': campaign.draw_date,
        })
