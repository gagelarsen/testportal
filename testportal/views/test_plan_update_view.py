from django.views.generic.edit import UpdateView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin

from testportal.models import TestPlan
from testportal.views.form_view_mixins import ReturnToReferrerMixin


TEST_PLAN_FIELDS = [
    'name', 'suite', 'description', 'developers',
    'features_to_test', 'notes',
]


class TestPlanFormContextMixin(ReturnToReferrerMixin):
    fields = TEST_PLAN_FIELDS


class TestPlanUpdateView(LoginRequiredMixin, TestPlanFormContextMixin, UpdateView):
    model = TestPlan


class TestPlanCreateView(LoginRequiredMixin, TestPlanFormContextMixin, CreateView):
    model = TestPlan