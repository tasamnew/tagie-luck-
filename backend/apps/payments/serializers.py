from rest_framework import serializers
from .models import Payment, Refund, PaymentMethod


class PaymentMethodSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = PaymentMethod
        fields = [
            'id', 'name', 'provider_type', 'account_holder_name', 'account_number',
            'instructions', 'logo', 'logo_url', 'is_active', 'campaigns', 'created_at'
        ]

    def get_logo_url(self, obj):
        if obj.logo:
            request = self.context.get('request')
            url = obj.logo.url
            return request.build_absolute_uri(url) if request else url
        return None


class PaymentSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    ticket_number = serializers.CharField(source='ticket.ticket_number', read_only=True)
    ticket_numbers = serializers.SerializerMethodField()
    payment_method_name = serializers.CharField(source='payment_method.name', read_only=True)
    payment_method_details = PaymentMethodSerializer(source='payment_method', read_only=True)
    customer_username = serializers.CharField(source='user.username', read_only=True)
    reviewed_by_username = serializers.CharField(source='reviewed_by.username', read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id', 'user', 'customer_username', 'campaign', 'campaign_title', 'ticket', 'ticket_number', 'ticket_numbers',
            'payment_method', 'payment_method_name', 'payment_method_details',
            'provider', 'amount', 'currency', 'quantity', 'status',
            'transaction_reference', 'provider_transaction_id', 'customer_transaction_reference',
            'proof_image', 'review_note', 'failure_reason',
            'is_demo', 'verified_at', 'reviewed_at', 'reviewed_by_username', 'created_at'
        ]
        read_only_fields = [
            'id', 'user', 'customer_username', 'ticket', 'ticket_number', 'ticket_numbers',
            'payment_method_name', 'payment_method_details', 'provider', 'amount', 'currency',
            'status', 'transaction_reference', 'review_note', 'failure_reason',
            'is_demo', 'verified_at', 'reviewed_at', 'reviewed_by_username', 'created_at'
        ]

    def get_ticket_numbers(self, obj):
        # support multi-ticket purchases
        nums = list(obj.purchased_tickets.values_list('ticket_number', flat=True))
        if not nums and obj.ticket_id:
            return [obj.ticket.ticket_number]
        return nums


class InitiatePaymentSerializer(serializers.Serializer):
    campaign_id = serializers.IntegerField()
    provider = serializers.ChoiceField(choices=Payment.PROVIDER_CHOICES, default=Payment.PROVIDER_SANDBOX)
    idempotency_key = serializers.CharField(required=False, allow_blank=True)


class CreatePaymentRequestSerializer(serializers.Serializer):
    campaign_id = serializers.IntegerField()
    payment_method_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, default=1)
    customer_transaction_reference = serializers.CharField(max_length=120)
    proof_image = serializers.ImageField()


class ApprovePaymentSerializer(serializers.Serializer):
    review_note = serializers.CharField(required=False, allow_blank=True, default='')


class RejectPaymentSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class VerifyPaymentSerializer(serializers.Serializer):
    provider_transaction_id = serializers.CharField(required=False, allow_blank=True, default='')
    verification_payload = serializers.JSONField(required=False, default=dict)
