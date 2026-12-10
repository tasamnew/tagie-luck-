from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

User = get_user_model()


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_and_login(self):
        res = self.client.post('/api/auth/register/', {
            'username': 'testuser',
            'email': 'test@example.com',
            'phone_number': '+251900000000',
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!',
            'full_name': 'Test User'
        }, format='json')
        self.assertEqual(res.status_code, 201)
        self.assertTrue(User.objects.filter(username='testuser').exists())

        login = self.client.post('/api/auth/login/', {'username': 'testuser', 'password': 'StrongPass123!'}, format='json')
        self.assertEqual(login.status_code, 200)
        self.assertIn('access', login.data)

    def test_me_requires_auth(self):
        res = self.client.get('/api/auth/me/')
        self.assertEqual(res.status_code, 401)
        # Ensure no user data is leaked
        self.assertNotIn('email', res.data)
        self.assertNotIn('username', res.data)

    def test_me_returns_authenticated_user(self):
        user = User.objects.create_user(username='meuser', email='me@example.com', password='StrongPass123!')
        self.client.force_authenticate(user=user)
        res = self.client.get('/api/auth/me/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['username'], 'meuser')
        self.assertEqual(res.data['email'], 'me@example.com')
