from rest_framework import serializers
from .models import Category, Product, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'icon', 'image', 'is_active', 'products_count']

    def get_products_count(self, obj):
        # `CategoryViewSet` annotates this; fall back to a query if a category
        # is serialized from somewhere else (e.g. right after create/update).
        annotated = getattr(obj, 'products_count', None)
        if annotated is not None:
            return annotated
        return obj.products.filter(is_deleted=False).count()


class ProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ProductImage
        fields = ['id', 'product', 'image', 'image_url', 'alt_text', 'is_primary', 'sort_order']
        extra_kwargs = {'image': {'required': False}}

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get('request')
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url

    def validate_image(self, value):
        if value:
            valid_types = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
            if hasattr(value, 'content_type') and value.content_type not in valid_types:
                raise serializers.ValidationError('Only JPG, PNG, WEBP, or GIF images are allowed.')
            if hasattr(value, 'size') and value.size > 5 * 1024 * 1024:
                raise serializers.ValidationError('Image size must be 5MB or less.')
        return value


class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_slug = serializers.CharField(source='category.slug', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'category', 'category_name', 'category_slug', 'name', 'slug', 'brand', 'model_name',
            'description', 'condition', 'retail_value', 'currency', 'is_active', 'is_featured', 'specifications',
            'images', 'created_at'
        ]


class ProductWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            'id', 'category', 'name', 'slug', 'brand', 'model_name', 'description', 'condition',
            'retail_value', 'currency', 'is_active', 'is_featured', 'specifications'
        ]


