"""Result attribution, list filters, and the category write gate."""
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from testportal.access import CATEGORY_MANAGER_GROUP_NAME
from testportal.models import Suite, TestCase, TestCategory, TestResult, TestSubcategory


def _make_case(suite, name, category, subcategory):
    return TestCase.objects.create(
        name=name,
        test_case_id=name,
        steps='Steps',
        suite=suite,
        category=category,
        subcategory=subcategory,
        status='active',
        test_type='manual',
    )


class ResultAttributionTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.caller = user_model.objects.create_user(username='caller', password='password123')
        cls.colleague = user_model.objects.create_user(username='colleague', password='password123')
        cls.token = Token.objects.create(user=cls.caller)
        cls.test_case = _make_case(
            Suite.objects.create(name='AttribSuite', active=True),
            'Attrib Case',
            TestCategory.objects.create(category='AttribCategory'),
            TestSubcategory.objects.create(subcategory='AttribSubcategory'),
        )

    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    def _create(self, **extra):
        payload = {'result': 'pass', 'test_case': self.test_case.id, 'result_date': '2026-02-01', **extra}
        return self.client.post(reverse('testportal_api:test_result_list'), payload, format='json')

    def test_create_without_user_credits_the_caller(self):
        response = self._create()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TestResult.objects.get().user, self.caller)

    def test_create_naming_a_colleague_credits_the_colleague(self):
        response = self._create(user=self.colleague.id)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TestResult.objects.get().user, self.colleague)

    def test_partial_update_without_user_keeps_the_existing_user(self):
        result = TestResult.objects.create(
            result='pass', user=self.colleague, test_case=self.test_case, result_date=date(2026, 2, 1),
        )

        response = self.client.patch(
            reverse('testportal_api:test_result_detail', kwargs={'pk': result.id}), {'note': 'retested'}, format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        result.refresh_from_db()
        self.assertEqual(result.note, 'retested')
        self.assertEqual(result.user, self.colleague)


class ListFilterTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        user = get_user_model().objects.create_user(username='filter-user', password='password123')
        category = TestCategory.objects.create(category='FilterCategory')
        subcategory = TestSubcategory.objects.create(subcategory='FilterSubcategory')
        cls.suite_a = Suite.objects.create(name='FilterSuiteA', active=True)
        cls.suite_b = Suite.objects.create(name='FilterSuiteB', active=True)
        cls.case_a = _make_case(cls.suite_a, 'Filter Case A', category, subcategory)
        cls.case_b = _make_case(cls.suite_b, 'Filter Case B', category, subcategory)
        cls.match = TestResult.objects.create(
            result='pass', user=user, test_case=cls.case_a, result_date=date(2026, 2, 1),
        )
        TestResult.objects.create(result='fail', user=user, test_case=cls.case_a, result_date=date(2026, 2, 2))
        TestResult.objects.create(result='pass', user=user, test_case=cls.case_b, result_date=date(2026, 2, 1))

    def _result_ids(self, params):
        response = self.client.get(reverse('testportal_api:test_result_list'), params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return sorted(row['id'] for row in response.json())

    def test_results_filter_by_test_case_and_date(self):
        ids = self._result_ids({'test_case': self.case_a.id, 'result_date': '2026-02-01'})

        self.assertEqual(ids, [self.match.id])

    def test_results_filter_by_suite_name(self):
        ids = self._result_ids({'suite': self.suite_b.name})

        self.assertEqual(ids, list(TestResult.objects.filter(test_case=self.case_b).values_list('id', flat=True)))

    def test_malformed_date_filter_is_a_bad_request(self):
        response = self.client.get(reverse('testportal_api:test_result_list'), {'result_date': 'not-a-date'})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_suites_filter_by_name(self):
        response = self.client.get(reverse('testportal_api:suite_list'), {'name': self.suite_a.name})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row['id'] for row in response.json()], [self.suite_a.id])

    def test_unknown_or_empty_filters_are_rejected_instead_of_returning_everything(self):
        results_url = reverse('testportal_api:test_result_list')
        suites_url = reverse('testportal_api:suite_list')
        cases = [
            (results_url, {'tset_case': '1'}, 'tset_case'),
            (results_url, {'test_case': '', 'result_date': '2026-12-01'}, 'test_case'),
            (results_url, {'suite': ' '}, 'suite'),
            (results_url, {'test_case': ['1', '2']}, 'test_case'),
            (suites_url, {'suite': self.suite_a.name}, 'suite'),
        ]
        for url, params, bad_param in cases:
            with self.subTest(params=params):
                response = self.client.get(url, params)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(list(response.json()), [bad_param])

    def test_format_override_is_not_treated_as_a_filter(self):
        response = self.client.get(reverse('testportal_api:suite_list'), {'name': self.suite_a.name, 'format': 'json'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row['id'] for row in response.json()], [self.suite_a.id])

    def test_browsable_filter_form_with_blank_fields_still_filters(self):
        response = self.client.get(
            reverse('testportal_api:test_result_list'),
            {'test_case': '', 'result_date': '', 'suite': self.suite_b.name},
            HTTP_ACCEPT='text/html',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row['test_case'] for row in response.data], [self.case_b.id])


class CategoryWritePermissionMixin:
    """Run against both the category and the subcategory detail endpoints."""

    model = None
    field = None
    url_name = None

    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.member = user_model.objects.create_user(username='plain-member', password='password123')
        cls.manager = user_model.objects.create_user(username='cat-manager', password='password123')
        cls.manager.groups.add(Group.objects.get_or_create(name=CATEGORY_MANAGER_GROUP_NAME)[0])

    def setUp(self):
        self.row = self.model.objects.create(**{self.field: 'Unreferenced Row'})
        self.url = reverse(self.url_name, kwargs={'pk': self.row.id})

    def test_anyone_can_read_it(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_non_manager_cannot_delete_it(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(self.model.objects.filter(id=self.row.id).exists())

    def test_category_manager_can_delete_it(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(self.model.objects.filter(id=self.row.id).exists())

    def test_deleting_one_still_in_use_is_a_conflict(self):
        references = {
            'category': TestCategory.objects.create(category='Other Category'),
            'subcategory': TestSubcategory.objects.create(subcategory='Other Subcategory'),
            self.field: self.row,
        }
        _make_case(Suite.objects.create(name='InUseSuite', active=True), 'In Use Case', **references)
        self.client.force_authenticate(user=self.manager)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(self.model.objects.filter(id=self.row.id).exists())


class CategoryWritePermissionTests(CategoryWritePermissionMixin, APITestCase):
    model = TestCategory
    field = 'category'
    url_name = 'testportal_api:test_category_detail'


class SubcategoryWritePermissionTests(CategoryWritePermissionMixin, APITestCase):
    model = TestSubcategory
    field = 'subcategory'
    url_name = 'testportal_api:test_subcategory_detail'
