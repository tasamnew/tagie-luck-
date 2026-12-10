from django.contrib import admin
from .models import Ticket
@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_number', 'campaign', 'user', 'status', 'is_demo', 'confirmed_at')
    list_filter = ('status', 'is_demo')
    search_fields = ('ticket_number', 'user__username', 'campaign__title')
