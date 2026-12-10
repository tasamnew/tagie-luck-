from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from common.models import TimeStampedModel


class User(AbstractUser):
    """Custom user supporting email/phone and role-aware admin access."""
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=30, unique=True, null=True, blank=True)
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)
    display_name = models.CharField(max_length=80, blank=True)

    # notification preferences
    notify_email = models.BooleanField(default=True)
    notify_sms = models.BooleanField(default=False)
    notify_campaign_updates = models.BooleanField(default=True)
    notify_winner_announcements = models.BooleanField(default=True)

    REQUIRED_FIELDS = ['email']

    def __str__(self):
        return self.username

    @property
    def public_display_name(self):
        # Privacy-safe name for winner announcements
        if self.display_name:
            return self.display_name
        name = self.get_full_name().strip()
        if name:
            parts = name.split()
            if len(parts) == 1:
                return parts[0]
            return f"{parts[0]} {parts[-1][0]}."
        if len(self.username) <= 2:
            return self.username[0] + "***"
        return self.username[0] + "***" + self.username[-1]


class UserProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=150, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='Ethiopia')
    address_line = models.CharField(max_length=255, blank=True)  # private, never public
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(blank=True)

    def __str__(self):
        return f"Profile({self.user.username})"


class Role(TimeStampedModel):
    """
    Named roles for admin separation.
    Canonical names: super_admin, campaign_manager, finance_admin, support_staff.
    """
    name = models.SlugField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.name


class UserRole(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='role_assignments')
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='assignments')
    active = models.BooleanField(default=True)
    assigned_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='roles_granted'
    )

    class Meta:
        unique_together = ('user', 'role')

    def __str__(self):
        return f"{self.user} -> {self.role}"


class VerificationToken(TimeStampedModel):
    PURPOSE_EMAIL = 'email_verify'
    PURPOSE_PHONE = 'phone_verify'
    PURPOSE_PASSWORD_RESET = 'password_reset'
    PURPOSE_CHOICES = [
        (PURPOSE_EMAIL, 'Email verification'),
        (PURPOSE_PHONE, 'Phone verification'),
        (PURPOSE_PASSWORD_RESET, 'Password reset'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='verification_tokens')
    purpose = models.CharField(max_length=30, choices=PURPOSE_CHOICES)
    token = models.CharField(max_length=128, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def is_valid(self):
        return self.used_at is None and self.expires_at >= timezone.now()

    def mark_used(self):
        self.used_at = timezone.now()
        self.save(update_fields=['used_at'])
