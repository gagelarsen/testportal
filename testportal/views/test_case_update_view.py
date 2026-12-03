from django.views.generic.edit import UpdateView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin

from testportal.models import TestCase
from testportal.views.form_view_mixins import ReturnToReferrerMixin


TEST_CASE_FIELDS = [
    'name', 'test_case_id', 'notes', 'steps', 'suite',
    'tags', 'category', 'subcategory', 'test_plan',
    'status', 'test_type'
]


class TestCaseFormContextMixin(ReturnToReferrerMixin):
    fields = TEST_CASE_FIELDS


class TestCaseUpdateView(LoginRequiredMixin, TestCaseFormContextMixin, UpdateView):
    model = TestCase


class TestCaseCreateView(LoginRequiredMixin, TestCaseFormContextMixin, CreateView):
    model = TestCase