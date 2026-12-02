from django_filters.rest_framework import DjangoFilterBackend
from django.contrib.auth import get_user_model
from rest_framework import viewsets, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.serializers import UUIDField
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
# TODO: replace IsAdminUser with IsAdmin from users.permissions once it exists
# (an admin is a user with is_staff=True, which is what IsAdminUser checks)
from rest_framework.permissions import IsAuthenticated
from users.permissions import AdminPermission

from .filters import TicketFilter, SprintFilter
from .models import Ticket, Sprint
from .serializers import TicketSerializer, SprintSerializer

User = get_user_model()

class TicketPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

class BaseModelViewSet(viewsets.ModelViewSet):
    pagination_class = TicketPagination
    filter_backends = [DjangoFilterBackend]

    read_actions = ('list', 'retrieve')

    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated()]

        return [IsAuthenticated(), AdminPermission()]

    def collection_response(self, queryset, serializer_class):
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

        if(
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
        # the creator is always the authenticated user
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
    def user_tickets(self, request, user_id = None):
        """Retrieve tickets assigneed to a specific user."""

        user_id = UUIDField().run_validation(user_id)

        if(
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
        permission_classes=[IsAuthenticated, AdminPermission]
    )
    def assignee_change(self, request, pk=None):
        ticket = self.get_object()

        assignee_id = request.data.get('assignee')

        if not assignee_id:
            return Response(
                {'detail': 'assignee is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            assignee = User.objects.get(id=assignee_id)
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        ticket.assignee = assignee
        ticket.save(update_fields=['assignee'])

        return Response(
            TicketSerializer(ticket).data,
            status=status.HTTP_200_OK
        )

    @action(
        detail=True,
        methods=['patch'],
        permission_classes=[IsAuthenticated, AdminPermission]
    )
    def creator_change(self, request, pk=None):
        
        ticket = self.get_object()

        creator_id = request.data.get('creator')

        if not creator_id:
            return Response(
                {'detail': 'creator is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            creator = User.objects.get(id=creator_id)
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        ticket.creator = creator
        ticket.save(update_fields=['creator'])

        return Response(
            TicketSerializer(ticket).data,
            status=status.HTTP_200_OK
        )

    @action(
        detail=True,
        methods=['patch'],
        permission_classes=[IsAuthenticated, AdminPermission]
    )
    def sprint_change(self, request, pk=None):
        ticket = self.get_object()

        sprint_id = request.data.get('sprint')

        if sprint_id is None:
            ticket.sprint = None
            ticket.save(update_fields=['sprint'])

            return Response(
                TicketSerializer(ticket).data,
                status=status.HTTP_200_OK
            )

        try:
            sprint = Sprint.objects.get(id=sprint_id)
        except Sprint.DoesNotExist:
            return Response(
                {'detail': 'Sprint not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        if sprint.status == Sprint.Status.CLOSED:
            return Response(
                {
                    'detail':
                    'Cannot assign ticket to a closed sprint.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        ticket.sprint = sprint
        ticket.save(update_fields=['sprint'])

        return Response(
            TicketSerializer(ticket).data,
            status=status.HTTP_200_OK
        )

class SprintViewSet(BaseModelViewSet):
    queryset = Sprint.objects.select_related('created_by')
    serializer_class = SprintSerializer
    filterset_class = SprintFilter

    read_actions = [
        'list',
        'retrieve',
        'tickets'
    ]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def filter_queryset(self, queryset):
        """Apply sprint filters only to sprint collections"""

        if self.action == 'list':
            return super().filter_queryset(queryset)

        return queryset

    @extend_schema(request=None, responses=SprintSerializer)
    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        """Close a sprint. Only administrators may do this"""

        sprint = self.get_object()

        if sprint.status != Sprint.Status.CLOSED:
            sprint.status = Sprint.Status.CLOSED

            sprint.save(
                update_fields = ['status', 'updated_at']
            )

        serializer = self.get_serializer(sprint)

        return Response(
            serializer.data,
            status = status.HTTP_200_OK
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