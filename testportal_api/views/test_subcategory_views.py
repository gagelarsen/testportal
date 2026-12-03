from rest_framework import generics

from testportal.models import TestSubcategory

from testportal_api.permissions import CategoryManagerOrReadOnly
from testportal_api.serializers import TestSubcategorySerializer


class TestSubcategoryDetail(generics.RetrieveDestroyAPIView):
    queryset = TestSubcategory.objects.all()
    serializer_class = TestSubcategorySerializer
    permission_classes = [CategoryManagerOrReadOnly]
