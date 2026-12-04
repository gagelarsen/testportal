from django.views.generic.edit import UpdateView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin

from testportal.models import TestResult
from testportal.views.form_view_mixins import ReturnToReferrerMixin


TEST_RESULT_FIELDS = [
    'result',
    'note',
    'user',
    'test_case',
    'result_date',
    'duration',
    'bug_id',
]


class TestResultFormContextMixin(ReturnToReferrerMixin):
    fields = TEST_RESULT_FIELDS


class TestResultUpdateView(LoginRequiredMixin, TestResultFormContextMixin, UpdateView):
    model = TestResult


class TestResultCreateView(LoginRequiredMixin, TestResultFormContextMixin, CreateView):
    model = TestResult