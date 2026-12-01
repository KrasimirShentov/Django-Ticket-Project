"""
Views for the user-related operations
"""
from rest_framework import (
    generics,
    permissions,
    authentication,
    views,
    status
)
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.settings import api_settings
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from django.contrib.auth import get_user_model

from users.serializers import (
    UserSerializer,
    AuthTokenSerializer,
    PromoteUserSerializer,
    DemoteUserSerializer,
    DeactivateUserSerializer
)

from users.permissions import (
    SuperUserPermission,
    AdminPermission
)


class RegisterUserView(generics.CreateAPIView):
    """
    Create (register) a new user in the system.
    """
    serializer_class = UserSerializer
    permission_classes = (permissions.AllowAny,)


class CreateTokenView(ObtainAuthToken):
    """
    Create a new auth token for the user.
    """
    serializer_class = AuthTokenSerializer
    permission_classes = (permissions.AllowAny,)
    renderer_classes = api_settings.DEFAULT_RENDERER_CLASSES
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'


class LogoutUserView(views.APIView):
    """
    Logout the authenticated user and invalidate their token.
    """
    authentication_classes = (authentication.TokenAuthentication,)
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        """
        Redefine behaviour on POST request.
        """
        request.user.auth_token.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


class ManageUserView(generics.RetrieveUpdateAPIView):
    """
    Manage the authenticated user.
    """
    serializer_class = UserSerializer
    authentication_classes = (authentication.TokenAuthentication,)
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        """
        Retieve and return authenticated user.
        """
        return self.request.user


class BaseSuperUserPatchView(generics.UpdateAPIView):
    """Base PATCH view for superuser-only user state transitions."""
    queryset = get_user_model().objects.all()
    permission_classes = (permissions.IsAuthenticated, SuperUserPermission)
    http_method_names = ['patch']


class PromoteUserView(BaseSuperUserPatchView):
    """Promote a user to an admin."""
    serializer_class = PromoteUserSerializer


class DemoteUserView(BaseSuperUserPatchView):
    """Demote an admin to employee."""
    serializer_class = DemoteUserSerializer


class DeactivateUserView(BaseSuperUserPatchView):
    """Deactivate a user's profile."""
    serializer_class = DeactivateUserSerializer


class ListUsersView(generics.ListAPIView):
    """
    List all users

    Access granted to admins and superusers.
    """
    queryset = get_user_model().objects.all().order_by('email')
    serializer_class = UserSerializer
    permission_classes = (permissions.IsAuthenticated, AdminPermission)
