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


class FunctionEndpointAccessTests(APITestCase):
    """Method and CSRF rules on the hand-written write endpoints."""

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='func-user', password='password123')
        cls.suite = Suite.objects.create(name='FuncSuite', active=True)
        cls.test_case = TestCase.objects.create(
            name='Func Case',
            test_case_id='FUNC-1',
            steps='Steps',
            suite=cls.suite,
            category=TestCategory.objects.create(category='FuncCategory'),
            subcategory=TestSubcategory.objects.create(subcategory='FuncSubcategory'),
            status='active',
            test_type='manual',
        )

    def setUp(self):
        self.result = TestResult.objects.create(
            result='pass', user=self.user, test_case=self.test_case, result_date=date(2026, 3, 20),
        )
        self.delete_url = reverse(
            'testportal_api:delete_test_results_for_date_and_suite',
            kwargs={'suite': self.suite.name, 'month': 3, 'day': 20, 'year': 2026},
        )

    def test_anonymous_get_on_delete_results_is_rejected_and_deletes_nothing(self):
        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(TestResult.objects.filter(id=self.result.id).exists())

    def test_authenticated_get_on_delete_results_is_not_allowed(self):
        self.client.login(username='func-user', password='password123')

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(TestResult.objects.filter(id=self.result.id).exists())

    def test_get_on_copy_result_is_not_allowed(self):
        self.client.login(username='func-user', password='password123')
        url = reverse('testportal_api:copy_result_to_latest', kwargs={'result_id': self.result.id})

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_session_post_needs_csrf_token(self):
        csrf_client = self.client_class(enforce_csrf_checks=True)
        csrf_client.login(username='func-user', password='password123')

        rejected = csrf_client.post(self.delete_url)
        self.assertEqual(rejected.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(TestResult.objects.filter(id=self.result.id).exists())

        csrf_client.get(reverse('login'))
        accepted = csrf_client.post(self.delete_url, HTTP_X_CSRFTOKEN=csrf_client.cookies['csrftoken'].value)
        self.assertEqual(accepted.status_code, status.HTTP_201_CREATED)
        self.assertFalse(TestResult.objects.filter(id=self.result.id).exists())

    def test_form_endpoints_reject_json_bodies_without_a_server_error(self):
        self.client.login(username='func-user', password='password123')
        urls = [
            reverse('testportal_api:upload_test_cases'),
            reverse('testportal_api:duplicate_suite', kwargs={'suite_id': self.suite.id}),
            reverse('testportal_api:upload_test_results', kwargs={'pk': self.suite.id}),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.post(url, {'json': {'test_cases': []}, 'new_name': None}, format='json')

                self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)
