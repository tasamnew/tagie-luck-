from django.apps import AppConfig


class ProductsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.products'

    def ready(self):
        from common.caching import connect_public_cache_invalidation
        from .models import Category, Product, ProductImage

        connect_public_cache_invalidation(Category, Product, ProductImage)
