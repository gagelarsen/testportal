from django.contrib.auth import get_user_model
from django.test import TestCase


class AccountUrlTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user(username='account-user', password='correct-password')

    def test_password_reset_is_not_routed(self):
        response = self.client.get('/accounts/password_reset/')

        self.assertEqual(response.status_code, 404)

    def test_login_page_logs_in_and_returns_home(self):
        self.assertEqual(self.client.get('/accounts/login/').status_code, 200)

        response = self.client.post(
            '/accounts/login/', {'username': 'account-user', 'password': 'correct-password'}
        )

        self.assertRedirects(response, '/', fetch_redirect_response=False)
        self.assertIn('_auth_user_id', self.client.session)

    def test_logout_ends_the_session(self):
        self.client.login(username='account-user', password='correct-password')

        response = self.client.post('/accounts/logout/')

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_failed_login_keeps_the_username_but_not_the_password(self):
        response = self.client.post('/accounts/login/', {'username': 'account-user', 'password': 'Sekr1t-value'})

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Sekr1t-value')
        self.assertContains(response, 'value="account-user"')
