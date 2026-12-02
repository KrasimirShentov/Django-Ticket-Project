"""
Custom permissions class for the users' roles.
"""
from rest_framework.permissions import BasePermission


class SuperUserPermission(BasePermission):
    """
    Allow access to superusers only.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_superuser
        )


class AdminPermission(BasePermission):
    """
    Allow access to admins.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_staff
        )
