from testportal.models import TestSubcategory

from testportal_api.serializers import TestSubcategorySerializer
from testportal_api.views.test_category_views import ManagedCategoryDetail


class TestSubcategoryDetail(ManagedCategoryDetail):
    queryset = TestSubcategory.objects.all()
    serializer_class = TestSubcategorySerializer
