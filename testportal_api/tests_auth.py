"""Request-level checks of the API's authentication and permission defaults.

Reads are public; every write needs a session login or an API token.
"""
from datetime import date

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from testportal.models import Suite, TestCase, TestCategory, TestResult, TestSubcategory


class ApiAuthenticationDefaultsTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='auth-user', password='password123')
        cls.token = Token.objects.create(user=cls.user)
        suite = Suite.objects.create(name='AuthSuite', active=True)
        cls.test_case = TestCase.objects.create(
            name='Auth Case',
            test_case_id='AUTH-1',
            steps='Original steps',
            suite=suite,
            category=TestCategory.objects.create(category='AuthCategory'),
            subcategory=TestSubcategory.objects.create(subcategory='AuthSubcategory'),
            status='active',
            test_type='manual',
        )

    def _result_payload(self):
        return {
            'result': 'pass',
            'test_case': self.test_case.id,
            'result_date': date(2026, 1, 5).isoformat(),
            'user': self.user.id,
        }

    def test_anonymous_read_of_results_is_allowed(self):
        response = self.client.get(reverse('testportal_api:test_result_list'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_anonymous_create_is_rejected_with_token_challenge(self):
        response = self.client.post(
            reverse('testportal_api:test_result_list'), self._result_payload(), format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response['WWW-Authenticate'], 'Token')
        self.assertFalse(TestResult.objects.exists())

    def test_anonymous_update_and_delete_are_rejected(self):
        url = reverse('testportal_api:test_case_detail', kwargs={'pk': self.test_case.id})

        patch_response = self.client.patch(url, {'steps': 'Changed'}, format='json')
        delete_response = self.client.delete(url)

        self.assertEqual(patch_response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(delete_response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.test_case.refresh_from_db()
        self.assertEqual(self.test_case.steps, 'Original steps')

    def test_token_create_is_allowed(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

        response = self.client.post(
            reverse('testportal_api:test_result_list'), self._result_payload(), format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TestResult.objects.count(), 1)

    def test_invalid_token_is_rejected_even_on_read(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token not-a-real-key')

        response = self.client.get(reverse('testportal_api:test_result_list'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_other_authorization_scheme_is_treated_as_anonymous(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token.key}')

        response = self.client.get(reverse('testportal_api:test_result_list'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
