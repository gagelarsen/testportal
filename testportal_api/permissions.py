from rest_framework.permissions import SAFE_METHODS, BasePermission

from testportal.access import can_manage_categories


class CategoryManagerOrReadOnly(BasePermission):
    """Anyone may read; only users who can manage categories in the web UI may write."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or can_manage_categories(request.user)
