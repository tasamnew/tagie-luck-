from django.apps import AppConfig


class DrawsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.draws'

    def ready(self):
        from common.caching import connect_public_cache_invalidation
        from .models import DrawRecord, Winner

        connect_public_cache_invalidation(DrawRecord, Winner)
