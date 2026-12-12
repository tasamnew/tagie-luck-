from rest_framework import permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import generics

from common.caching import AnonymousListCacheMixin
from apps.campaigns.models import Campaign
from .models import DrawRecord, Winner
from .serializers import DrawRecordSerializer, PublicWinnerSerializer, AdminWinnerSerializer
from .services import (
    evaluate_draw_readiness, run_automatic_draw, publish_draw,
    claim_winner, mark_prize_given, DrawError,
)
from apps.auditlog.utils import log_action


class DrawReadinessView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request, campaign_id):
        campaign = Campaign.objects.filter(pk=campaign_id).first()
        if not campaign:
            return Response({'detail': 'Campaign not found.'}, status=404)
        ready, reasons, eligible_count = evaluate_draw_readiness(campaign)
        return Response({
            'campaign_id': campaign.id,
            'campaign': campaign.title,
            'status': campaign.status,
            'draw_trigger': campaign.draw_trigger,
            'ready': ready,
            'reasons': reasons,
            'eligible_tickets_count': eligible_count,
            'max_tickets': campaign.max_tickets,
            'closes_at': campaign.closes_at,
            'legal_authorization_verified': campaign.legal_authorization_verified,
            'has_draw_record': hasattr(campaign, 'draw_record'),
        })


class RunDrawView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, campaign_id):
        try:
            draw, created = run_automatic_draw(campaign_id=campaign_id, actor=request.user, request=request, force=bool(request.data.get('force')))
        except DrawError as e:
            return Response({'detail': str(e)}, status=400)

        return Response({
            'created': created,
            'draw': DrawRecordSerializer(draw).data,
            'message': 'Draw generated. Winner selected securely on backend. Publish when authorized.'
        }, status=201 if created else 200)


class PublishDrawView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, campaign_id):
        try:
            draw = publish_draw(campaign_id=campaign_id, actor=request.user, request=request)
        except DrawError as e:
            return Response({'detail': str(e)}, status=400)
        return Response(DrawRecordSerializer(draw).data)


class AdminDrawDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAdminUser]
    serializer_class = DrawRecordSerializer
    lookup_field = 'campaign_id'
    queryset = DrawRecord.objects.select_related('campaign', 'winner_user')


class PublicWinnersView(AnonymousListCacheMixin, generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = PublicWinnerSerializer
    cache_prefix = 'winners'
    cache_timeout = 60

    def get_queryset(self):
        return Winner.objects.select_related(
            'campaign', 'campaign__product', 'draw_record'
        ).prefetch_related(
            'campaign__product__images'
        ).filter(
            draw_record__status=DrawRecord.STATUS_PUBLISHED,
            campaign__allow_public_winner_name=True,
        ).order_by('-draw_record__selected_at')


class ClaimWinnerView(APIView):
    """Winner marks their prize as claimed."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, winner_id):
        try:
            winner = claim_winner(winner_id=winner_id, user=request.user, request=request)
        except Winner.DoesNotExist:
            return Response({'detail': 'Winner record not found.'}, status=404)
        except DrawError as e:
            return Response({'detail': str(e)}, status=400)
        return Response({
            'detail': 'Prize claim recorded.',
            'winner': PublicWinnerSerializer(winner).data,
        })


class AdminWinnerListView(generics.ListAPIView):
    """Admin/staff list of winners and prize-claim status."""
    permission_classes = [permissions.IsAdminUser]
    serializer_class = AdminWinnerSerializer

    def get_queryset(self):
        qs = Winner.objects.select_related(
            'campaign', 'campaign__product', 'user', 'draw_record'
        ).order_by('-created_at')
        claim_status = self.request.query_params.get('claim_status')
        if claim_status:
            qs = qs.filter(claim_status=claim_status)
        return qs


class MarkPrizeGivenView(APIView):
    """Admin marks the prize as handed over to the winner."""
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, winner_id):
        try:
            winner = mark_prize_given(winner_id=winner_id, actor=request.user, request=request)
        except Winner.DoesNotExist:
            return Response({'detail': 'Winner record not found.'}, status=404)
        except DrawError as e:
            return Response({'detail': str(e)}, status=400)
        return Response({
            'detail': 'Prize marked as given.',
            'winner': AdminWinnerSerializer(winner).data,
        })


class PublicDrawResultView(APIView):
    """Public result for a campaign (only if published)."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, campaign_id):
        try:
            draw = DrawRecord.objects.select_related('campaign', 'winner').get(campaign_id=campaign_id)
        except DrawRecord.DoesNotExist:
            return Response({'detail': 'No draw result.'}, status=404)
        if draw.status != DrawRecord.STATUS_PUBLISHED:
            # Don't leak winner before publish
            return Response({'detail': 'Result not published yet.', 'status': draw.status}, status=403)
        return Response({
            'campaign_id': draw.campaign_id,
            'campaign': draw.campaign.title,
            'campaign_slug': draw.campaign.slug,
            'winning_ticket_number': draw.winning_ticket_number,
            'winner_public_name': draw.winner.public_display_name,
            'selected_at': draw.selected_at,
            'published_at': draw.published_at,
            'eligible_tickets_count': draw.eligible_tickets_count,
            'selection_method': draw.selection_method,
            'eligibility_snapshot_hash': draw.eligibility_snapshot_hash,
            'public_seed_hash': draw.public_seed_hash,
            'reveal_seed': draw.reveal_seed,
        })
