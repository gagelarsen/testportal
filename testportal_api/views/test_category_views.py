from django.db.models.deletion import ProtectedError
from rest_framework import generics, status
from rest_framework.response import Response

from testportal.models import TestCategory

from testportal_api.permissions import CategoryManagerOrReadOnly
from testportal_api.serializers import TestCategorySerializer


class ManagedCategoryDetail(generics.RetrieveDestroyAPIView):
    """Read by anyone; deleted only by category managers, and only once nothing uses it."""

    permission_classes = [CategoryManagerOrReadOnly]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {'detail': 'Still used by test cases or bug verifications. Move them to another one first.'},
                status=status.HTTP_409_CONFLICT,
            )


class TestCategoryDetail(ManagedCategoryDetail):
    queryset = TestCategory.objects.all()
    serializer_class = TestCategorySerializer
