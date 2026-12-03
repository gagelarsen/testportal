from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.authtoken.models import Token

from testportal.views.help_view import HELP_FILE


class ApiTokenViewTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.user = user_model.objects.create_user(username='token-user', password='password123')
        cls.other = user_model.objects.create_user(username='token-other', password='password123')
        cls.other_token = Token.objects.create(user=cls.other)

    def setUp(self):
        self.url = reverse('testportal:api_token_view')

    def test_anonymous_visitor_is_sent_to_login(self):
        response = self.client.get(self.url)

        self.assertRedirects(response, f"{reverse('login')}?next={self.url}", fetch_redirect_response=False)

    def test_user_without_token_can_create_one_and_never_sees_another_users_key(self):
        self.client.login(username='token-user', password='password123')

        before = self.client.get(self.url)
        self.assertContains(before, 'Create token')
        self.assertNotContains(before, self.other_token.key)

        self.client.post(self.url)

        key = Token.objects.get(user=self.user).key
        after = self.client.get(self.url)
        self.assertContains(after, key)
        self.assertNotContains(after, self.other_token.key)

    def test_page_is_never_cached(self):
        self.client.login(username='token-user', password='password123')

        response = self.client.get(self.url)

        cache_control = response['Cache-Control']
        for directive in ('no-cache', 'no-store', 'private'):
            self.assertIn(directive, cache_control)

    def test_regenerate_replaces_the_key_without_exposing_it_outside_the_page(self):
        old_key = Token.objects.create(user=self.user).key
        self.client.login(username='token-user', password='password123')

        response = self.client.post(self.url)

        new_key = Token.objects.get(user=self.user).key
        self.assertNotEqual(new_key, old_key)
        self.assertEqual(response.status_code, 302)
        self.assertNotIn(new_key, response['Location'])
        for cookie in response.cookies.values():
            self.assertNotIn(new_key, cookie.value)

        self.client.logout()
        api_response = self.client.post(
            reverse('testportal_api:suite_list'),
            {'name': 'Should Not Exist'},
            HTTP_AUTHORIZATION=f'Token {old_key}',
        )
        self.assertEqual(api_response.status_code, 401)


class HelpViewTests(TestCase):

    @override_settings(PUBLIC_BASE_URL='https://testportal.example')
    def test_public_page_uses_the_configured_base_url(self):
        # The request arrives over plain HTTP on the test host; the examples
        # must still use the configured https address.
        response = self.client.get(reverse('testportal:help_view'))

        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        placeholders = HELP_FILE.read_text(encoding='utf-8').count('{{BASE_URL}}')
        self.assertGreater(placeholders, 0)
        self.assertEqual(body.count('https://testportal.example/'), placeholders)
        self.assertNotIn('{{BASE_URL}}', body)
        self.assertNotIn('http://testserver', body)
