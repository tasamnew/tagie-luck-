from django.contrib import admin
from .models import DrawRecord, Winner
@admin.register(DrawRecord)
class DrawRecordAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'winning_ticket_number', 'eligible_tickets_count', 'status', 'selected_at', 'published_at')
    readonly_fields = ('campaign','eligible_tickets_count','winning_ticket','winning_ticket_number','winner_user','selection_method','selected_at','selected_by_system','triggered_by','eligibility_snapshot_hash','public_seed_hash','reveal_seed','created_at','updated_at')
@admin.register(Winner)
class WinnerAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'public_display_name', 'user', 'claim_status', 'claimed_at', 'prize_given_at', 'created_at')
    list_filter = ('claim_status',)
