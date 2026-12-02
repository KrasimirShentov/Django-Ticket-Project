"""
    Serializers for ticket and sprint management.

    Handle data representation, input validation
    and ticket relationship updates.            
"""
from rest_framework import serializers
from .models import Sprint, Ticket

from django.contrib.auth import get_user_model

User = get_user_model()


class TicketSerializer(serializers.ModelSerializer):
    """
        Serialize and validate ticket data.

        Handle ticket creation, retrieval and updates,
        including validation of sprint assignments            
    """

    class Meta:
        model = Ticket
        fields = [
            'id', 'title', 'description', 'assignee', 'creator',
            'estimation', 'priority', 'status', 'sprint', 'created_at', 'updated_at',
        ]
        # creator is set from request.user in the view, never by the client
        read_only_fields = ['id', 'created_at', 'updated_at']

    # estimation >= 0, priority in (low, medium, high) and "assignee / sprint must exist"
    # are validated automatically by DRF (PositiveIntegerField, TextChoices, ForeignKey).

    def validate_sprint(self, sprint):
        """A ticket cannot be put into a closed sprint (null = backlog is always fine)."""
        if sprint is None:
            return sprint
        moving_to_new_sprint = self.instance is None or self.instance.sprint_id != sprint.id
        if sprint.status == Sprint.Status.CLOSED and moving_to_new_sprint:
            raise serializers.ValidationError(
                'Cannot assign a ticket to a closed sprint.')
        return sprint


class SprintSerializer(serializers.ModelSerializer):
    """
        Serialize and validate sprint data.

        Vlidate sprint dates and protect automatically
        managed fields from client modification            
    """

    class Meta:
        model = Sprint
        fields = '__all__'
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def validate(self, attrs):
        """
            Validate the sprint date range.

            Use existing instace values when validation partial
            updates to ensure the resulting date range is valid.            
        """

        start_date = attrs.get(
            'start_date',
            self.instance.start_date if self.instance else None)

        end_date = attrs.get(
            'end_date',
            self.instance.end_date if self.instance else None)

        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError(
                'End date must be after start_date date'
            )

        return attrs


class TicketAssigneeChangeSerializer(serializers.ModelSerializer):
    """
        Handle changes to a ticket's assignee.

        Accept an existing user's ID or null to unassign the ticket.            
    """
    
    assignee = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        allow_null=True,
        required=False,
    )

    class Meta:
        model = Ticket
        fields = ['assignee']


class TicketCreatorChangeSerializer(serializers.ModelSerializer):
    """
        Handle changes to a ticket's creator using an existing user ID.            
    """

    creator = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all()
    )

    class Meta:
        model = Ticket
        fields = ['creator']


class TicketSprintChangeSerializer(serializers.ModelSerializer):
    """
        Handle changes to a ticket's sprint assignment.

        Allow tickets to move between eligible sprints
        or return to the backlog.
    """
    sprint = serializers.PrimaryKeyRelatedField(
        queryset=Sprint.objects.all(),
        allow_null=True,
        required=False,
    )

    class Meta:
        model = Ticket
        fields = ['sprint']

    def validate_sprint(self, sprint):
        """
            Validate the requested sprint assignment.

            Reject new assignments to close sprints while allowing
            unchanged assignments and moves to the backlog            
        """
        
        if sprint is None:
            return sprint

        ticket = self.instance

        moving_to_new_sprint = (
            ticket is None
            or ticket.sprint_id != sprint.id
        )

        if (
            sprint.status == Sprint.Status.CLOSED
            and moving_to_new_sprint
        ):
            raise serializers.ValidationError(
                'Cannot assign a ticket to a closed sprint.'
            )

        return sprint
