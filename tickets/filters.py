"""
   Filter definitions for ticket and sprint API collections         
"""
import django_filters
from .models import Ticket, Sprint


class TicketFilter(django_filters.FilterSet):
    """
        Define the available ticket filters                
    """
    
    # ?created_after=YYYY-MM-DD&created_before=YYYY-MM-DD
    created = django_filters.DateFromToRangeFilter(field_name='created_at')
    # ?updated_after=YYYY-MM-DD&updated_before=YYYY-MM-DD
    updated = django_filters.DateFromToRangeFilter(field_name='updated_at')

    class Meta:
        model = Ticket
        fields = ['priority', 'assignee', 'status', 'sprint']


class SprintFilter(django_filters.FilterSet):
    """
        Support filtering sprints by status and creator            
    """

    class Meta:
        model = Sprint
        fields = ['status', 'created_by']
