import secrets
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import VerificationToken, UserProfile
from .serializers import (
    RegisterSerializer, UserSerializer, ProfileUpdateSerializer, PasswordChangeSerializer
)
from common.permissions import HasRole
from apps.auditlog.utils import log_action

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def perform_create(self, serializer):
        user = serializer.save()
        # Create email verification token (console email in dev)
        token = secrets.token_urlsafe(32)
        VerificationToken.objects.create(
            user=user,
            purpose=VerificationToken.PURPOSE_EMAIL,
            token=token,
            expires_at=timezone.now() + timedelta(hours=24),
        )
        send_mail(
            subject='Verify your TAGIE LUCK account',
            message=f'Your verification token is: {token}\n(Use the API /api/auth/verify-email/ to confirm.)',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
        log_action(actor=user, action='user.registered', target=user, request=self.request)


class MeView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return ProfileUpdateSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return Response(UserSerializer(request.user).data)


class PasswordChangeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({'detail': 'Old password is incorrect.'}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        log_action(actor=user, action='user.password_changed', target=user, request=request)
        return Response({'detail': 'Password changed successfully.'})


class VerifyEmailView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        token = request.data.get('token')
        vt = VerificationToken.objects.filter(token=token, purpose=VerificationToken.PURPOSE_EMAIL).select_related('user').first()
        if not vt or not vt.is_valid():
            return Response({'detail': 'Invalid or expired token.'}, status=status.HTTP_400_BAD_REQUEST)
        vt.user.is_email_verified = True
        vt.user.save(update_fields=['is_email_verified'])
        vt.mark_used()
        return Response({'detail': 'Email verified successfully.'})


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        user = User.objects.filter(email=email).first()
        # Always return success to avoid account enumeration
        if user:
            token = secrets.token_urlsafe(32)
            VerificationToken.objects.create(
                user=user,
                purpose=VerificationToken.PURPOSE_PASSWORD_RESET,
                token=token,
                expires_at=timezone.now() + timedelta(hours=2),
            )
            send_mail(
                subject='Reset your TAGIE LUCK password',
                message=f'Your password reset token is: {token}\n(Use /api/auth/password-reset/confirm/.)',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        return Response({'detail': 'If the account exists, a reset token has been sent.'})


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        token = request.data.get('token')
        new_password = request.data.get('new_password')
        if not new_password:
            return Response({'detail': 'new_password is required.'}, status=400)
        vt = VerificationToken.objects.filter(token=token, purpose=VerificationToken.PURPOSE_PASSWORD_RESET).select_related('user').first()
        if not vt or not vt.is_valid():
            return Response({'detail': 'Invalid or expired token.'}, status=status.HTTP_400_BAD_REQUEST)
        from django.contrib.auth.password_validation import validate_password
        validate_password(new_password, vt.user)
        vt.user.set_password(new_password)
        vt.user.save()
        vt.mark_used()
        return Response({'detail': 'Password reset successful.'})


class LogoutView(APIView):
    """Blacklist refresh token (JWT logout)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh = request.data.get('refresh')
        if not refresh:
            return Response({'detail': 'refresh token required'}, status=400)
        try:
            token = RefreshToken(refresh)
            token.blacklist()
        except Exception:
            return Response({'detail': 'Invalid token.'}, status=400)
        return Response({'detail': 'Logged out.'})


class AdminUserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = User.objects.all().order_by('-date_joined')
    search_fields = ['username', 'email', 'phone_number', 'display_name']
    filterset_fields = ['is_active', 'is_staff', 'is_email_verified']

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get('q')
        if q:
            from django.db.models import Q
            qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q) | Q(phone_number__icontains=q))
        return qs
