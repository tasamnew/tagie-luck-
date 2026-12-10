from rest_framework import viewsets, permissions, filters, parsers, status
from rest_framework.response import Response
from django.db.models.deletion import ProtectedError
from django_filters.rest_framework import DjangoFilterBackend
from common.permissions import IsAdminOrReadOnly
from .models import Category, Product, ProductImage
from .serializers import CategorySerializer, ProductSerializer, ProductWriteSerializer, ProductImageSerializer


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = 'slug'
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['name', 'description']
    filterset_fields = ['is_active']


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
        except ProtectedError as exc:
            related = sorted({
                obj.__class__.__name__
                for obj in exc.protected_objects
            })
            related_label = ', '.join(related) if related else 'related records'
            return Response(
                {
                    'detail': (
                        'Cannot delete this product because it is still used '
                        f'by other records. Blocked by: {related_label}. '
                        'Remove those related records first.'
                    ),
                    'related_objects': related,
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    def get_queryset(self):
        qs = super().get_queryset()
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

