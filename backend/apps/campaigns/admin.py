from django.contrib import admin, messages
from django.utils import timezone

from .models import Campaign, CampaignRule, CampaignStatusHistory


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ('title', 'product', 'status', 'ticket_price', 'max_tickets', 'tickets_sold_count', 'is_demo', 'legal_authorization_verified')
    list_filter = ('status', 'is_demo', 'is_paid', 'draw_trigger')
    search_fields = ('title', 'product__name')
    prepopulated_fields = {'slug': ('title',)}
    actions = ('publish_campaigns', 'activate_campaigns')

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change and obj.pk:
            previous_status = (
                Campaign.objects.filter(pk=obj.pk)
                .values_list('status', flat=True)
                .first()
            )

        # Keep published_at/status-history in sync with status changes made in
        # Django Admin, exactly like the API's perform_create/perform_update.
        if obj.status in {Campaign.STATUS_PUBLISHED, Campaign.STATUS_ACTIVE} and not obj.published_at:
            obj.published_at = timezone.now()

        super().save_model(request, obj, form, change)

        if previous_status != obj.status:
            CampaignStatusHistory.objects.create(
                campaign=obj,
                from_status=previous_status or '',
                to_status=obj.status,
                changed_by=request.user,
                reason='Status changed in Django Admin',
            )

        if obj.status in {Campaign.STATUS_PUBLISHED, Campaign.STATUS_ACTIVE} and not obj.can_enable_paid():
            messages.warning(
                request,
                f'"{obj.title}" is {obj.get_status_display().lower()}, but real paid '
                'entries remain disabled until legal authorization is verified and linked '
                '(or DEMO_MODE is disabled). The campaign will still be listed publicly.',
            )

    def _set_status(self, request, queryset, new_status, reason):
        updated = 0
        for campaign in queryset.exclude(status=new_status):
            previous_status = campaign.status
            campaign.status = new_status
            if new_status in {Campaign.STATUS_PUBLISHED, Campaign.STATUS_ACTIVE} and not campaign.published_at:
                campaign.published_at = timezone.now()
            campaign.save(update_fields=['status', 'published_at', 'updated_at'])
            CampaignStatusHistory.objects.create(
                campaign=campaign,
                from_status=previous_status,
                to_status=new_status,
                changed_by=request.user,
                reason=reason,
            )
            updated += 1
        self.message_user(
            request,
            f'{updated} campaign(s) set to {new_status}.',
            messages.SUCCESS,
        )

    @admin.action(description='Publish selected campaigns')
    def publish_campaigns(self, request, queryset):
        self._set_status(request, queryset, Campaign.STATUS_PUBLISHED, 'Published from Django Admin')

    @admin.action(description='Activate selected campaigns')
    def activate_campaigns(self, request, queryset):
        self._set_status(request, queryset, Campaign.STATUS_ACTIVE, 'Activated from Django Admin')


admin.site.register(CampaignRule)
admin.site.register(CampaignStatusHistory)
