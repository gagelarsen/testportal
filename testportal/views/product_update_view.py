from django.views.generic.edit import UpdateView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin

from testportal.models import Product
from testportal.views.form_view_mixins import ReturnToReferrerMixin


PRODUCT_FIELDS = [
    'name', 'version',
]


class ProductFormContextMixin(ReturnToReferrerMixin):
    fields = PRODUCT_FIELDS


class ProductUpdateView(LoginRequiredMixin, ProductFormContextMixin, UpdateView):
    model = Product


class ProductCreateView(LoginRequiredMixin, ProductFormContextMixin, CreateView):
    model = Product