"""

Admin panel for the tickets app.

"""

from django.contrib import admin

from .models import Sprint, Ticket


class TicketInline(admin.TabularInline):

    """

    Show the sprint's tickets on the sprint page (read-only).

    """

    model = Ticket

    fields = ['title', 'assignee', 'priority', 'status', 'estimation']

    readonly_fields = fields

    extra = 0

    can_delete = False

    show_change_link = True

    def has_add_permission(self, request, obj=None):

        return False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):

    """

    Admin config for tickets.

    """

    list_display = [

        'title',

        'assignee',

        'priority',

        'status',

        'estimation',

        'sprint',

        'created_at',

    ]

    list_filter = [

        'priority',

        'status',

        'sprint',

        'created_at',

    ]

    search_fields = [

        'title',

        'description',

        'assignee__email',

        'assignee__name',

    ]

    readonly_fields = [

        'id',

        'creator',

        'created_at',

        'updated_at',

    ]

    autocomplete_fields = ['assignee', 'sprint']

    list_select_related = ['assignee', 'sprint']

    fieldsets = (

        (None, {'fields': ('id', 'title', 'description')}),

        ('Planning', {'fields': ('assignee', 'priority',
         'status', 'estimation', 'sprint')}),

        ('Audit', {'fields': ('creator', 'created_at', 'updated_at')}),

    )

    def save_model(self, request, obj, form, change):
        """

        The creator is always the logged-in admin, never chosen by hand.

        """

        if not change:

            obj.creator = request.user

        super().save_model(request, obj, form, change)


@admin.register(Sprint)
class SprintAdmin(admin.ModelAdmin):

    """

    Admin config for sprints.

    """

    list_display = [

        'name',

        'status',

        'start_date',

        'end_date',

        'created_by',

    ]

    list_filter = [

        'status',

        'start_date',

    ]

    search_fields = [

        'name',

        'description',

    ]

    readonly_fields = [

        'id',

        'created_by',

        'created_at',

        'updated_at',

    ]

    inlines = [TicketInline]

    def save_model(self, request, obj, form, change):
        """

        The sprint's creator is always the logged-in admin.

        """

        if not change:

            obj.created_by = request.user

        super().save_model(request, obj, form, change)
