import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Ticket(models.Model):
    """
        Represent a work item with an optional assignee and sprint.

        Tickets without an assigned sprint belong to the backlog
    """

    class Priority(models.TextChoices):
        """
            Define the available ticket priority levels.
        """

        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'

    class Status(models.TextChoices):
        """
            Define the available stages of a ticket's workflow.
        """

        TODO = "TODO", "To Do"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        IN_REVIEW = "IN_REVIEW", "In Review"
        DONE = "DONE", "Done"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='assigned_tickets',
    )
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_tickets',
        editable=False
    )

    estimation = models.PositiveIntegerField()
    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.TODO)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    sprint = models.ForeignKey(
        'Sprint',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='tickets'
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def clean(self):
        """
            Prevents tickets from being newly assigned to closed sprints.

            Allow existing tickets in closed sprints to be edited
            without chaning their sprint assignment.            
        """

        super().clean()

        if self.sprint_id is None:
            return

        if self.sprint.status != Sprint.Status.CLOSED:
            return

        previous_sprint_id = (
            Ticket.objects.filter(pk=self.pk)
            .values_list('sprint_id', flat=True)
            .first()
        )

        if previous_sprint_id != self.sprint_id:
            raise ValidationError("Cannot assign ticket to a closed sprint!")

    @property
    def is_backlog(self):
        """
            Returns whether the ticket belongs to the backlog.
        """
        return self.sprint_id is None


class Sprint(models.Model):
    """
        Represent a time period during which tickets are organized.

        Sprints can be active or closed. Deleting a sprint moves
        its associated tickets back to the backlog            
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        CLOSED = "CLOSED", "Closed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=100)
    description = models.TextField(
        blank=True
    )

    start_date = models.DateField()
    end_date = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_sprints"
    )
    created_at = models.DateTimeField(
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        """
            Ensure the sprint end date is not before its start date.            
        """
        super().clean()

        if self.start_date > self.end_date:
            raise ValidationError(
                "End date cannot be set before start date"
            )

    def __str__(self):
        return self.name
