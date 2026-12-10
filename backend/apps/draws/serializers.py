from rest_framework import serializers
from .models import DrawRecord, Winner


class DrawRecordSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    campaign_slug = serializers.CharField(source='campaign.slug', read_only=True)

    class Meta:
        model = DrawRecord
        fields = [
            'id', 'campaign', 'campaign_title', 'campaign_slug', 'eligible_tickets_count',
            'winning_ticket_number', 'winner_user', 'selection_method', 'selected_at',
            'eligibility_snapshot_hash', 'public_seed_hash', 'reveal_seed',
            'status', 'published_at', 'notes'
        ]


class PublicWinnerSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    campaign_slug = serializers.CharField(source='campaign.slug', read_only=True)
    product_name = serializers.CharField(source='campaign.product.name', read_only=True)
    product_image = serializers.SerializerMethodField()
    ticket_number = serializers.CharField(source='draw_record.winning_ticket_number', read_only=True)
    selected_at = serializers.DateTimeField(source='draw_record.selected_at', read_only=True)
    claimed_at = serializers.DateTimeField(read_only=True)
    prize_given_at = serializers.DateTimeField(read_only=True)
    is_claimed = serializers.BooleanField(read_only=True)
    is_prize_given = serializers.BooleanField(read_only=True)

    class Meta:
        model = Winner
        fields = [
            'id', 'public_display_name', 'campaign_title', 'campaign_slug', 'product_name', 'product_image',
            'ticket_number', 'selected_at', 'claim_status', 'claimed_at', 'prize_given_at',
            'is_claimed', 'is_prize_given', 'created_at'
        ]

    def get_product_image(self, obj):
        product = obj.campaign.product
        # return relative path; frontend can prefix
        img = product.images.filter(is_primary=True).first() or product.images.first()
        return img.image.url if img and img.image else None


class AdminWinnerSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    campaign_slug = serializers.CharField(source='campaign.slug', read_only=True)
    product_name = serializers.CharField(source='campaign.product.name', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    ticket_number = serializers.CharField(source='draw_record.winning_ticket_number', read_only=True)
    selected_at = serializers.DateTimeField(source='draw_record.selected_at', read_only=True)
    claim_status_display = serializers.CharField(source='get_claim_status_display', read_only=True)

    class Meta:
        model = Winner
        fields = [
            'id', 'campaign', 'campaign_title', 'campaign_slug', 'product_name',
            'public_display_name', 'user', 'username', 'email', 'ticket_number',
            'selected_at', 'claim_status', 'claim_status_display', 'claimed_at',
            'prize_given_at', 'created_at',
        ]
