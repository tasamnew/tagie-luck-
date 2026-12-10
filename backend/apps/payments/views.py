from rest_framework import generics, permissions, status, parsers
from rest_framework.response import Response
from rest_framework.views import APIView
from django.conf import settings

from .models import Payment, PaymentMethod
from .serializers import (
    PaymentSerializer, InitiatePaymentSerializer, VerifyPaymentSerializer,
    PaymentMethodSerializer, CreatePaymentRequestSerializer, ApprovePaymentSerializer, RejectPaymentSerializer
)
from .services import initiate_payment, verify_payment, create_payment_request, approve_payment, reject_payment, PaymentError
from apps.auditlog.utils import log_action


class PaymentMethodListView(generics.ListAPIView):
    """Public: list active payment methods. Optional ?campaign_id= to filter."""
    serializer_class = PaymentMethodSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = PaymentMethod.objects.filter(is_active=True).order_by('name')
        campaign_id = self.request.query_params.get('campaign_id')
        if campaign_id:
            from django.db.models import Q
            qs = qs.filter(Q(campaigns__isnull=True) | Q(campaigns__id=campaign_id)).distinct()
        return qs


class AdminPaymentMethodListCreateView(generics.ListCreateAPIView):
    serializer_class = PaymentMethodSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = PaymentMethod.objects.all().order_by('-created_at')
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]


class AdminPaymentMethodDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PaymentMethodSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = PaymentMethod.objects.all()
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]


class InitiatePaymentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        ser = InitiatePaymentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            payment, created = initiate_payment(
                user=request.user,
                campaign_id=ser.validated_data['campaign_id'],
                provider=ser.validated_data['provider'],
                idempotency_key=ser.validated_data.get('idempotency_key'),
                request=request,
            )
        except PaymentError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        data = PaymentSerializer(payment, context={'request': request}).data
        data['created'] = created
        data['sandbox_note'] = (
            'Sandbox/demo payment created. Use POST /api/payments/<id>/sandbox-confirm/ to simulate provider confirmation.'
            if payment.provider == Payment.PROVIDER_SANDBOX else
            'Payment initiated. Ticket will be confirmed only after verified provider confirmation.'
        )
        return Response(data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class SubmitPaymentProofView(APIView):
    """Customer submits manual payment proof for admin verification. No tickets issued."""
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]

    def post(self, request):
        ser = CreatePaymentRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            payment = create_payment_request(
                user=request.user,
                campaign_id=ser.validated_data['campaign_id'],
                payment_method_id=ser.validated_data['payment_method_id'],
                quantity=ser.validated_data['quantity'],
                customer_transaction_reference=ser.validated_data['customer_transaction_reference'],
                proof_image=ser.validated_data['proof_image'],
                request=request,
            )
        except PaymentError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'detail': 'Your payment is awaiting administrator approval.',
            'payment_request_reference': payment.transaction_reference,
            'payment': PaymentSerializer(payment, context={'request': request}).data,
        }, status=status.HTTP_201_CREATED)


class SandboxConfirmPaymentView(APIView):
    """Demo-only endpoint to simulate a successful provider confirmation."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        payment = Payment.objects.filter(pk=pk, user=request.user).first()
        if not payment:
            return Response({'detail': 'Payment not found.'}, status=404)
        if payment.provider != Payment.PROVIDER_SANDBOX and not payment.is_demo:
            return Response({'detail': 'Sandbox confirmation is only for sandbox/demo payments.'}, status=400)
        try:
            payment = verify_payment(
                payment_id=payment.id,
                provider_transaction_id=f"SBX-{payment.transaction_reference}",
                verification_payload={'provider_confirmed': True, 'mode': 'sandbox'},
                actor=request.user,
                request=request,
            )
        except PaymentError as e:
            return Response({'detail': str(e)}, status=400)
        return Response(PaymentSerializer(payment, context={'request': request}).data)


class ApprovePaymentView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        ser = ApprovePaymentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            payment, tickets = approve_payment(
                payment_id=pk,
                actor=request.user,
                request=request,
                review_note=ser.validated_data.get('review_note', ''),
            )
        except PaymentError as e:
            return Response({'detail': str(e)}, status=400)
        return Response({
            'detail': f'Payment approved. {len(tickets)} ticket(s) issued.',
            'payment': PaymentSerializer(payment, context={'request': request}).data,
            'ticket_numbers': [t.ticket_number for t in tickets],
        })


class RejectPaymentView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        ser = RejectPaymentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            payment = reject_payment(
                payment_id=pk,
                actor=request.user,
                reason=ser.validated_data['reason'],
                request=request,
            )
        except PaymentError as e:
            return Response({'detail': str(e)}, status=400)
        return Response({
            'detail': 'Payment rejected.',
            'payment': PaymentSerializer(payment, context={'request': request}).data,
        })


class ManualVerifyPaymentView(APIView):
    """Admin-only manual verification (for authorized manual/offline reconciliation)."""
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        ser = VerifyPaymentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            payment = verify_payment(
                payment_id=pk,
                provider_transaction_id=ser.validated_data.get('provider_transaction_id', ''),
                verification_payload=ser.validated_data.get('verification_payload', {}),
                actor=request.user,
                request=request,
            )
        except PaymentError as e:
            return Response({'detail': str(e)}, status=400)
        return Response(PaymentSerializer(payment, context={'request': request}).data)


class MyPaymentsView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).select_related(
            'campaign', 'ticket', 'payment_method', 'reviewed_by'
        ).prefetch_related('purchased_tickets').order_by('-created_at')


class AdminPaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = Payment.objects.select_related('campaign', 'ticket', 'user', 'payment_method', 'reviewed_by').prefetch_related('purchased_tickets').all().order_by('-created_at')
    filterset_fields = ['status', 'provider', 'campaign', 'is_demo', 'payment_method']
    search_fields = ['transaction_reference', 'provider_transaction_id', 'customer_transaction_reference', 'user__username', 'user__email']


class PaymentConfigView(APIView):
    """Expose safe provider config status (no secrets)."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({
            'demo_mode': settings.DEMO_MODE,
            'sandbox_mode': settings.PAYMENT_SANDBOX,
            'providers': {
                'telebirr': {'enabled': settings.TELEBIRR_CONFIG.get('enabled', False), 'sandbox': settings.TELEBIRR_CONFIG.get('sandbox', True), 'configured': bool(settings.TELEBIRR_CONFIG.get('app_id'))},
                'cbe_birr': {'enabled': settings.CBE_BIRR_CONFIG.get('enabled', False), 'sandbox': settings.CBE_BIRR_CONFIG.get('sandbox', True), 'configured': bool(settings.CBE_BIRR_CONFIG.get('merchant_id'))},
                'sandbox': {'enabled': True, 'sandbox': True, 'configured': True},
            },
            'note': 'Real provider integrations require merchant credentials and server-to-server verification. Unverified notifications never confirm tickets.'
        })
