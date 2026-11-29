"""Ochrana případů před nepřihlášenými návštěvníky."""
from django.test import TestCase
from urllib.parse import urlencode

from crm.models import Case, Person


class AnonymousAccessTests(TestCase):
    def test_case_pages_require_login_and_posts_cannot_change_data(self):
        owner = Person.objects.create(name='Jana')
        case = Case.objects.create(title='Soukromý případ', company='Firma', owner=owner)
        for path in ('/', '/cases/new/', f'/cases/{case.pk}/', f'/cases/{case.pk}/edit/'):
            for method in ('get', 'post'):
                with self.subTest(path=path, method=method):
                    response = getattr(self.client, method)(path, {
                        'title': 'Změněno', 'company': 'Jiná firma', 'owner': owner.pk,
                    } if method == 'post' else {})
                    self.assertEqual(response.status_code, 302)
                    self.assertEqual(response.url, '/accounts/login/?' + urlencode({'next': path}, safe='/'))
        case.refresh_from_db()
        self.assertEqual(case.title, 'Soukromý případ')
        self.assertEqual(Case.objects.count(), 1)


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth import get_user_model
        cls.user = get_user_model().objects.create_user('jana', password='Test-password-123')

    def test_login_returns_to_requested_page_and_logout_blocks_access(self):
        response = self.client.get('/accounts/login/?next=/cases/new/')
        self.assertContains(response, 'Přihlásit se')
        response = self.client.post('/accounts/login/?next=/cases/new/', {
            'username': 'jana', 'password': 'Test-password-123', 'next': '/cases/new/',
        })
        self.assertRedirects(response, '/cases/new/')
        response = self.client.get('/')
        self.assertContains(response, 'jana')
        self.assertContains(response, 'Odhlásit se')
        self.assertEqual(self.client.get('/accounts/logout/').status_code, 405)
        self.assertRedirects(self.client.post('/accounts/logout/'), '/accounts/login/')
        self.assertRedirects(self.client.get('/'), '/accounts/login/?next=/')

    def test_invalid_credentials_do_not_grant_access(self):
        for password in ('wrong-password', ''):
            response = self.client.post('/accounts/login/', {'username': 'jana', 'password': password})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context['form'].errors)
            self.assertEqual(self.client.get('/').status_code, 302)

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save()
        response = self.client.post('/accounts/login/', {
            'username': 'jana', 'password': 'Test-password-123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertEqual(self.client.get('/').status_code, 302)

    def test_external_next_is_not_used(self):
        response = self.client.post('/accounts/login/', {
            'username': 'jana', 'password': 'Test-password-123', 'next': 'https://example.com/',
        })
        self.assertRedirects(response, '/')

    def test_login_and_logout_require_csrf(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/accounts/login/', {
            'username': 'jana', 'password': 'Test-password-123',
        }).status_code, 403)
        client.force_login(self.user)
        self.assertEqual(client.post('/accounts/logout/').status_code, 403)
        self.assertEqual(client.get('/').status_code, 200)
