from rest_framework import serializers
from .models import Campaign, CampaignRule
from apps.products.serializers import ProductSerializer


class CampaignRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignRule
        fields = ['id', 'key', 'value', 'description']


class CampaignSerializer(serializers.ModelSerializer):
    product_detail = ProductSerializer(source='product', read_only=True)
    rules = CampaignRuleSerializer(many=True, read_only=True)
    remaining_tickets = serializers.IntegerField(read_only=True)
    progress_percent = serializers.FloatField(read_only=True)
    is_sold_out = serializers.BooleanField(read_only=True)
    is_open_for_entries = serializers.BooleanField(read_only=True)
    winner_public = serializers.SerializerMethodField()

    class Meta:
        model = Campaign
        fields = [
            'id', 'product', 'product_detail', 'title', 'slug', 'description',
            'ticket_price', 'currency', 'max_tickets', 'tickets_sold_count',
            'max_tickets_per_customer', 'min_tickets_per_purchase',
            'remaining_tickets', 'progress_percent', 'is_sold_out',
            'starts_at', 'closes_at', 'draw_date', 'status', 'draw_trigger',
            'is_paid', 'is_demo', 'legal_authorization_verified', 'authorization_reference',
            'authorization', 'terms_and_conditions', 'eligibility_requirements',
            'participation_instructions', 'refund_policy', 'winner_selection_rules', 'undersold_policy',
            'min_age', 'allow_public_winner_name', 'published_at', 'completed_at', 'is_open_for_entries',
            'rules', 'winner_public', 'created_at',
        ]
        read_only_fields = ['tickets_sold_count', 'published_at', 'completed_at', 'created_at']

    def get_winner_public(self, obj):
        # Only show public winner info when draw published
        if hasattr(obj, 'draw_record') and obj.draw_record.status == 'published':
            winner = getattr(obj.draw_record, 'winner', None)
            if winner:
                return {
                    'public_display_name': winner.public_display_name,
                    'ticket_number': obj.draw_record.winning_ticket_number,
                    'selected_at': obj.draw_record.selected_at,
                }
        return None


class CampaignWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = [
            'id', 'product', 'title', 'slug', 'description', 'ticket_price', 'currency',
            'max_tickets', 'max_tickets_per_customer', 'min_tickets_per_purchase',
            'starts_at', 'closes_at', 'draw_date', 'status', 'draw_trigger',
            'is_paid', 'is_demo', 'legal_authorization_verified', 'authorization_reference',
            'authorization', 'terms_and_conditions', 'eligibility_requirements',
            'participation_instructions', 'refund_policy', 'winner_selection_rules', 'undersold_policy',
            'min_age', 'allow_public_winner_name'
        ]

    def validate(self, attrs):
        instance = getattr(self, 'instance', None)
        is_paid = attrs.get('is_paid', instance.is_paid if instance else True)
        is_demo = attrs.get('is_demo', instance.is_demo if instance else False)
        legal_verified = attrs.get('legal_authorization_verified', instance.legal_authorization_verified if instance else False)
        auth = attrs.get('authorization', instance.authorization if instance else None)
        status = attrs.get('status', instance.status if instance else Campaign.STATUS_DRAFT)

        # Enforce: paid real campaigns cannot be published/active without authorization.
        activating_statuses = {Campaign.STATUS_PUBLISHED, Campaign.STATUS_ACTIVE}
        if status in activating_statuses and is_paid and not is_demo:
            from django.conf import settings
            if settings.REQUIRE_LEGAL_AUTH_FOR_PAID_CAMPAIGNS and (not legal_verified or not auth):
                raise serializers.ValidationError(
                    'Paid campaigns cannot be enabled until legal authorization is verified and linked.'
                )
            if settings.DEMO_MODE:
                raise serializers.ValidationError(
                    'Real paid campaigns cannot be enabled while DEMO_MODE is on. Use a demo campaign or disable DEMO_MODE after approvals.'
                )
        if is_paid and not is_demo and legal_verified and not auth:
            raise serializers.ValidationError('Verified paid campaigns must link an authorization record.')
        return attrs

