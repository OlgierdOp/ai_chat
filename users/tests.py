from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class BaseTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='testuser',
            password='testpass'
        )

    def create_authenticated_client(self):
        self.client.login(username='testuser', password='testpass')
        return self.client


class TestRegisterView(TestCase):

    def test_register_page_loads(self):
        register_url = reverse('users:register')
        response = self.client.get(register_url)

        self.assertEqual(response.status_code, 200)
        self.assertIn('users/register.html', [t.name for t in response.templates])

    def test_user_registration_success(self):
        register_url = reverse('users:register')
        response = self.client.post(register_url, {
            'username': 'newuser',
            'password1': 'testpass123!@#',
            'password2': 'testpass123!@#',
        })

        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_user_registration_password_mismatch(self):
        register_url = reverse('users:register')
        response = self.client.post(register_url, {
            'username': 'newuser',
            'password1': 'testpass123!@#',
            'password2': 'differentpass',
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newuser').exists())
        self.assertIn('password2', response.context['form'].errors)


class TestLoginView(BaseTestCase):

    def test_login_page_loads(self):
        login_url = reverse('users:login')
        response = self.client.get(login_url)

        self.assertEqual(response.status_code, 200)
        self.assertIn('users/login.html', [t.name for t in response.templates])

    def test_login_success(self):
        login_url = reverse('users:login')
        response = self.client.post(login_url, {
            'username': 'testuser',
            'password': 'testpass',
        })

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_invalid_credentials(self):
        login_url = reverse('users:login')
        response = self.client.post(login_url, {
            'username': 'testuser',
            'password': 'wrongpassword',
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_login_redirect_authenticated_user(self):
        self.create_authenticated_client()
        login_url = reverse('users:login')
        response = self.client.get(login_url)

        self.assertEqual(response.status_code, 302)


class TestLogoutView(BaseTestCase):

    def test_logout(self):
        self.create_authenticated_client()
        logout_url = reverse('users:logout')
        response = self.client.post(logout_url)

        self.assertEqual(response.status_code, 302)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
