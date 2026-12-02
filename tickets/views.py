"""
    API views for ticket and sprint management.

    Provide CRUD operations, role-based permissions,
    filtering, pagination and custom management ations.            
"""
from django_filters.rest_framework import DjangoFilterBackend
from django.contrib.auth import get_user_model
from rest_framework import viewsets, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.serializers import UUIDField
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from users.permissions import AdminPermission

from .filters import TicketFilter, SprintFilter
from .models import Ticket, Sprint
from .serializers import (
    TicketSerializer,
    SprintSerializer,
    TicketAssigneeChangeSerializer,
    TicketCreatorChangeSerializer,
    TicketSprintChangeSerializer,
)

User = get_user_model()


class TicketPagination(PageNumberPagination):
    """
        Configure pagination for ticket and sprint collections.            
    """

    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class BaseModelViewSet(viewsets.ModelViewSet):
    """
        Base ViewSet for ticket and sprint management.
    """

    pagination_class = TicketPagination
    filter_backends = [DjangoFilterBackend]

    read_actions = ('list', 'retrieve')

    def get_permissions(self):
        """
            Determine permissions based on the requested action.
        """

        if self.action in self.read_actions:
            return [IsAuthenticated()]

        return [IsAuthenticated(), AdminPermission()]

    def collection_response(self, queryset, serializer_class):
        """
            Serialize and return a collection of model instances.            
        """

        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = serializer_class(
                page,
                many=True,
                context=self.get_serializer_context()
            )

            return self.get_paginated_response(serializer.data)

        serializer = serializer_class(
            queryset,
            many=True,
            context=self.get_serializer_context()
        )

        return Response(serializer.data)

    def filter_tickets(self, queryset, restrict_assignee=True):
        """
            Validate and apply ticket filters to the given queryset
            Reject invalid filter values and reversed date ranges.

            Args:
                queryset: The ticket queryset to be filterred.
                restriction_assignee: Whether to enforce assignee
                filtering restrictions for employee

            Returns:
                The filtered ticket queryset

            Raises:
                ValidationError: If filter values or date ranges are invalid            
        """

        ticket_filter = TicketFilter(
            data=self.request.query_params,
            queryset=queryset,
            request=self.request
        )

        if not ticket_filter.is_valid():
            raise ValidationError(ticket_filter.errors)

        data = ticket_filter.form.cleaned_data

        for field in ('created', 'updated'):
            data_range = data.get(field)

            if (
                data_range is not None
                and data_range.start is not None
                and data_range.stop is not None
                and data_range.start > data_range.stop
            ):
                raise ValidationError({
                    field: 'End date cannot be before start date'
                })

        assignee = data.get('assignee')

        if (
            restrict_assignee
            and assignee is not None
            and not self.request.user.is_staff
            and assignee.pk != self.request.user.pk
        ):
            raise PermissionDenied(
                'You may only filter by your own user account.'
            )

        return ticket_filter.qs


class TicketViewSet(BaseModelViewSet):
    """
        Provide API endpoints for ticket management.            
    """

    queryset = Ticket.objects.select_related('assignee', 'creator', 'sprint')
    serializer_class = TicketSerializer
    filterset_class = TicketFilter

    read_actions = (
        'list',
        'retrieve',
        'backlog',
        'user_tickets'
    )

    def perform_create(self, serializer):
        """
            Assign the authenticated user as the creator of a new ticket.            
        """
        serializer.save(creator=self.request.user)

    def filter_queryset(self, queryset):
        """Apply filters only when retriveing a collection"""

        if self.action == 'list':
            return self.filter_tickets(queryset)

        return queryset

    @extend_schema(responses=TicketSerializer(many=True))
    @action(detail=False, methods=['get'])
    def backlog(self, request):
        """Backlog = tickets without a sprint."""
        queryset = self.get_queryset().filter(sprint__isnull=True)
        queryset = self.filter_tickets(queryset)

        return self.collection_response(
            queryset,
            TicketSerializer
        )

    @extend_schema(responses=TicketSerializer(many=True))
    @action(detail=False, methods=['get'],
            url_path=r'user/(?P<user_id>[^/.]+)',
            url_name='user-tickets')
    def user_tickets(self, request, user_id=None):
        """Retrieve tickets assigneed to a specific user."""

        user_id = UUIDField().run_validation(user_id)

        if (
            not request.user.is_staff
            and request.user.pk != user_id
        ):
            raise PermissionDenied(
                'You may only retrieve tickets assigned to yourself.'
            )

        user = get_object_or_404(User, pk=user_id)

        queryset = self.get_queryset().filter(
            assignee=user
        )

        queryset = self.filter_tickets(queryset)

        return self.collection_response(
            queryset,
            TicketSerializer
        )

    @action(
        detail=True,
        methods=['patch'],
        permission_classes=[IsAuthenticated, AdminPermission],
        serializer_class=TicketAssigneeChangeSerializer,
    )
    def assignee_change(self, request, pk=None):
        """
            Update the assignee of an existing ticket.            
        """

        ticket = self.get_object()

        serializer = TicketAssigneeChangeSerializer(
            ticket,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    @action(
        detail=True,
        methods=['patch'],
        permission_classes=[IsAuthenticated, AdminPermission],
        serializer_class=TicketCreatorChangeSerializer,
    )
    def creator_change(self, request, pk=None):
        """
            Update the creator of an existing ticket.            
        """

        ticket = self.get_object()

        serializer = TicketCreatorChangeSerializer(
            ticket,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        print(serializer.validated_data)
        serializer.save()

        return Response(serializer.data)

    @action(
        detail=True,
        methods=['patch'],
        permission_classes=[IsAuthenticated, AdminPermission],
        serializer_class=TicketSprintChangeSerializer,
    )
    def sprint_change(self, request, pk=None):
        """
            Update the sprint assignment of an existing ticket
        """

        ticket = self.get_object()

        serializer = TicketSprintChangeSerializer(
            ticket,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


class SprintViewSet(BaseModelViewSet):
    """
        Provide API endpoints for the sprint management            
    """

    queryset = Sprint.objects.select_related('created_by')
    serializer_class = SprintSerializer
    filterset_class = SprintFilter

    read_actions = [
        'list',
        'retrieve',
        'tickets'
    ]

    def perform_create(self, serializer):
        """
            Assign the authenticated user as the creator of a new sprint            
        """
                
        serializer.save(created_by=self.request.user)

    def filter_queryset(self, queryset):
        """Apply sprint filters only to sprint collections"""

        if self.action == 'list':
            return super().filter_queryset(queryset)

        return queryset

    @extend_schema(request=None, responses=SprintSerializer)
    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):  # pylint: disable=unused-argument
        """Close a sprint. Only administrators may do this"""

        sprint = self.get_object()

        if sprint.status != Sprint.Status.CLOSED:
            sprint.status = Sprint.Status.CLOSED

            sprint.save(
                update_fields=['status', 'updated_at']
            )

        serializer = self.get_serializer(sprint)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    @extend_schema(responses=TicketSerializer(many=True), filters=False,
                   parameters=[
                       OpenApiParameter(
                           name='priority',
                           type=OpenApiTypes.STR,
                           enum=Ticket.Priority.values,
                           description='Filter tickets by priority'
                       ),
                       OpenApiParameter(
                           name='assignee',
                           type=OpenApiTypes.UUID,
                           description='Filter tickets by assignee'
                       ),
        OpenApiParameter(
                           name='status',
                           type=OpenApiTypes.STR,
                           enum=Ticket.Status.values,
                           description='Filter tickets by status'
                       ),
        OpenApiParameter(
                           name='created_after',
                           type=OpenApiTypes.DATE,
                       ),
        OpenApiParameter(
                           name='created_before',
                           type=OpenApiTypes.DATE,
                       ),
        OpenApiParameter(
                           name='updated_after',
                           type=OpenApiTypes.DATE,
                       ),
        OpenApiParameter(
                           name='updated_before',
                           type=OpenApiTypes.DATE,
                       ),
    ])
    @action(detail=True, methods=['get'],
            serializer_class=TicketSerializer,
            filterset_class=TicketFilter)
    def tickets(self, request, pk=None):
        """Retrieve tickets belonging to a specific sprint."""

        sprint = get_object_or_404(
            self.get_queryset(),
            pk=pk
        )

        self.check_object_permissions(request, sprint)

        queryset = Ticket.objects.select_related(
            'assignee',
            'creator',
            'sprint'
        ).filter(sprint=sprint)

        queryset = self.filter_tickets(
            queryset,
            restrict_assignee=False
        )

        return self.collection_response(
            queryset,
            TicketSerializer
        )
