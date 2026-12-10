from django.contrib import admin
from .models import LegalAuthorization
@admin.register(LegalAuthorization)
class LegalAuthorizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'authority_name', 'reference_number', 'status', 'valid_from', 'valid_to')
    list_filter = ('status',)
