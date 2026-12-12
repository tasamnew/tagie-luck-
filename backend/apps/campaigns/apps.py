from django.apps import AppConfig


class CampaignsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.campaigns'

    def ready(self):
        from common.caching import connect_public_cache_invalidation
        from .models import Campaign, CampaignRule

        connect_public_cache_invalidation(Campaign, CampaignRule)
