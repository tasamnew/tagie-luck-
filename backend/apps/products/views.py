from rest_framework import viewsets, permissions, filters, parsers, status
from rest_framework.response import Response
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django_filters.rest_framework import DjangoFilterBackend
from common.permissions import IsAdminOrReadOnly
from common.caching import AnonymousListCacheMixin
from .models import Category, Product, ProductImage
from .serializers import CategorySerializer, ProductSerializer, ProductWriteSerializer, ProductImageSerializer


class CategoryViewSet(AnonymousListCacheMixin, viewsets.ModelViewSet):
    cache_prefix = 'categories'
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = 'slug'
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['name', 'description']
    filterset_fields = ['is_active']

    def get_queryset(self):
        # Count products in the database instead of issuing one COUNT query per
        # category when the serializer runs.
        return Category.objects.annotate(
            products_count=Count('products', filter=Q(products__is_deleted=False))
        )


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('category').prefetch_related('images').all()
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter, DjangoFilterBackend, filters.OrderingFilter]
    search_fields = ['name', 'brand', 'model_name', 'description', 'category__name']
    filterset_fields = ['category', 'is_active', 'is_featured', 'category__slug']
    ordering_fields = ['created_at', 'retail_value', 'name']
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return ProductWriteSerializer
        return ProductSerializer

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
        except ProtectedError:
            # Campaigns, tickets, payments, and draw history may reference this
            # product. Archive it without destroying that history.
            instance.is_active = False
            instance.is_deleted = True
            instance.save(update_fields=['is_active', 'is_deleted', 'updated_at'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    def get_queryset(self):
        qs = super().get_queryset().filter(is_deleted=False)
        # public sees active only unless staff
        if not (self.request.user.is_authenticated and self.request.user.is_staff):
            qs = qs.filter(is_active=True, category__is_active=True)
        return qs


class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.select_related('product').all()
    serializer_class = ProductImageSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    filterset_fields = ['product', 'is_primary']

