from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.products.models import Category, Product
from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile

User = get_user_model()


def make_test_image(name='test.jpg'):
    buf = BytesIO()
    Image.new('RGB', (10, 10), color='red').save(buf, format='JPEG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/jpeg')


class ProductApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser(username='adminp', email='adminp@e.com', password='Pass12345!')
        self.user = User.objects.create_user(username='userp', email='userp@e.com', password='Pass12345!')
        self.cat = Category.objects.create(name='Electronics', slug='electronics')

    def test_admin_can_create_update_delete_product(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post('/api/products/items/', {
            'category': self.cat.id,
            'name': 'Test Phone',
            'slug': 'test-phone',
            'brand': 'BrandX',
            'model_name': 'X1',
            'description': 'Desc',
            'condition': 'new',
            'retail_value': '1000.00',
            'currency': 'ETB',
            'is_active': True,
            'is_featured': False,
            'specifications': {'RAM': '8GB'}
        }, format='json')
        self.assertEqual(res.status_code, 201)
        slug = res.data['slug']

        upd = self.client.patch(f'/api/products/items/{slug}/', {'brand': 'BrandY'}, format='json')
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.data['brand'], 'BrandY')

        # image upload
        img = make_test_image()
        img_res = self.client.post('/api/products/images/', {'product': res.data['id'], 'image': img, 'alt_text': 'test', 'is_primary': True, 'sort_order': 0}, format='multipart')
        self.assertEqual(img_res.status_code, 201, img_res.data)
        self.assertIn('image_url', img_res.data)

        # public list shows product
        self.client.force_authenticate(None)
        public = self.client.get('/api/products/items/')
        self.assertEqual(public.status_code, 200)
        names = [p['name'] for p in (public.data.get('results', public.data))]
        self.assertIn('Test Phone', names)

        # delete
        self.client.force_authenticate(self.admin)
        del_res = self.client.delete(f'/api/products/items/{slug}/')
        self.assertIn(del_res.status_code, [204, 200])

    def test_non_admin_cannot_create_product(self):
        self.client.force_authenticate(self.user)
        res = self.client.post('/api/products/items/', {
            'category': self.cat.id, 'name': 'X', 'slug': 'x', 'retail_value': '1.00', 'currency': 'ETB'
        }, format='json')
        self.assertEqual(res.status_code, 403)
