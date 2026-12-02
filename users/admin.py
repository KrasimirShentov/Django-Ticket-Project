"""
Admin panel for the users app.
"""
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin


User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin config for the custom User model.
    """
    ordering = ['email']

    list_display = [
        'email',
        'name',
        'role',
        'is_staff',
        'is_active'
    ]

    list_filter = [
        'is_staff',
        'is_superuser',
        'is_active'
    ]

    search_fields = [
        'email',
        'name'
    ]

    readonly_fields = [
        'id',
        'role',
        'last_login'
    ]

    fieldsets = (
        (None, {'fields': ('id', 'email', 'password'), },),
        ('Personal Info', {'fields': ('name', 'role'), },),
        ('Permissions', {'fields': (
            'is_active',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
        ), },),
        ('Dates', {'fields': ('last_login',), },),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide'),
            'fields': (
                'email',
                'name',
                'password1',
                'password2',
                'is_active',
                'is_staff',
                'is_superuser',
            ),
        },),
    )
