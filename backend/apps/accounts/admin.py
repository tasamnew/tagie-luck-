from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, UserProfile, Role, UserRole, VerificationToken

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'phone_number', 'is_staff', 'is_active', 'is_email_verified')
    search_fields = ('username', 'email', 'phone_number')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('TAGIE LUCK', {'fields': ('phone_number', 'display_name', 'is_email_verified', 'is_phone_verified', 'notify_email', 'notify_sms', 'notify_campaign_updates', 'notify_winner_announcements')}),
    )

admin.site.register(UserProfile)
admin.site.register(Role)
admin.site.register(UserRole)
admin.site.register(VerificationToken)
