from rest_framework import serializers
from .models import Ticket


class TicketSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    campaign_slug = serializers.CharField(source='campaign.slug', read_only=True)
    product_name = serializers.CharField(source='campaign.product.name', read_only=True)
    payment_status = serializers.SerializerMethodField()
    draw_status = serializers.SerializerMethodField()
    winner_record_id = serializers.SerializerMethodField()
    winner_claim_status = serializers.SerializerMethodField()
    winner_claimed_at = serializers.SerializerMethodField()
    winner_prize_given_at = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            'id', 'ticket_number', 'campaign', 'campaign_title', 'campaign_slug', 'product_name',
            'status', 'price_amount', 'currency', 'is_demo', 'confirmed_at', 'created_at',
            'payment_status', 'draw_status', 'winner_record_id', 'winner_claim_status',
            'winner_claimed_at', 'winner_prize_given_at',
        ]

    def get_payment_status(self, obj):
        payment = getattr(obj, 'payment', None)
        return payment.status if payment else None

    def _winner_record(self, obj):
        campaign = obj.campaign
        draw = getattr(campaign, 'draw_record', None)
        if not draw or draw.winning_ticket_id != obj.id:
            return None
        return getattr(draw, 'winner', None)

    def get_draw_status(self, obj):
        campaign = obj.campaign
        if hasattr(campaign, 'draw_record'):
            dr = campaign.draw_record
            if dr.winning_ticket_id == obj.id:
                return 'won'
            return dr.status
        return 'not_drawn'

    def get_winner_record_id(self, obj):
        winner = self._winner_record(obj)
        return winner.id if winner else None

    def get_winner_claim_status(self, obj):
        winner = self._winner_record(obj)
        return winner.claim_status if winner else None

    def get_winner_claimed_at(self, obj):
        winner = self._winner_record(obj)
        return winner.claimed_at if winner else None

    def get_winner_prize_given_at(self, obj):
        winner = self._winner_record(obj)
        return winner.prize_given_at if winner else None
