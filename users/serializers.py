"""
Serializer for the User API.
"""
from django.contrib.auth import (
    get_user_model,
    authenticate
)

from rest_framework import serializers

from rest_framework.authtoken.models import Token


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for the user object.
    """
    class Meta:
        """
        Meta class for the User Serializer.
        """
        model = get_user_model()

        fields = [
            'id',
            'email',
            'password',
            'name',
            'role'
        ]

        read_only_fields = [
            'id',
            'role'
        ]

        extra_kwargs = {
            'password': {
                'write_only': True,
                'min_length': 5,
                'style': {'input_type': 'password'}
            }
        }

    def create(self, validated_data):
        """
        Create and return a user with encrypted password.
        """
        return get_user_model().objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        """
        Update and return a user.
        """
        password = validated_data.pop('password', None)
        user = super().update(instance, validated_data)

        if password:
            user.set_password(password)
            user.save()

        return user


class PromoteUserSerializer(serializers.ModelSerializer):
    """
    Promote user to admin.
    """
    class Meta:
        model = get_user_model()

        fields = [
            'id',
            'email',
            'name',
            'role'
        ]

        read_only_fields = fields

    def update(self, instance, validated_data):
        """
        Update the role of the user to admin.
        """
        instance.is_staff = True
        instance.save(update_fields=['is_staff'])

        return instance


class DemoteUserSerializer(serializers.ModelSerializer):
    """
    Demote user to employee.
    """
    class Meta:
        model = get_user_model()

        fields = [
            'id',
            'email',
            'name',
            'role'
        ]

        read_only_fields = fields

    def validate(self, attrs):
        """
        Check if it is tried to demote a superuser.
        """
        if self.instance and self.instance.is_superuser:
            raise serializers.ValidationError(
                'Superusers cannot be demoted.'
            )

        return attrs

    def update(self, instance, validated_data):
        """
        Update the role of the user to admin.
        """
        instance.is_staff = False
        instance.save(update_fields=['is_staff'])

        return instance


class DeactivateUserSerializer(serializers.ModelSerializer):
    """
    Deactivate user's account. (is_active = False)
    """
    class Meta:
        model = get_user_model()

        fields = [
            'id',
            'email',
            'name',
            'role',
            'is_active'
        ]

        read_only_fields = fields

    def validate(self, attrs):
        """
        Check if it is tried to deactivate a superuser.
        """
        if self.instance and self.instance.is_superuser:
            raise serializers.ValidationError(
                'Superusers cannot be deactivated.'
            )

        return attrs

    def update(self, instance, validated_data):
        """
        Update the active status of the user and
        delete the tokens associated with them.
        """
        instance.is_active = False
        instance.save(update_fields=['is_active'])
        Token.objects.filter(user=instance).delete()

        return instance


class AuthTokenSerializer(serializers.Serializer):
    """
    Serializer for the user authentication object.
    """
    email = serializers.EmailField()
    password = serializers.CharField(
        style = {'input_type': 'password'},
        trim_whitespace=False
    )

    def validate(self, attrs):
        """
        Validate and authenticate the user
        """
        email = attrs.get('email')
        password = attrs.get('password')

        user = authenticate(
            request=self.context.get('request'),
            username=email,
            password=password
        )

        if not user:
            msg = 'Unable to authenticate with provided credentials'
            raise serializers.ValidationError(msg, code='authentication')

        attrs['user'] = user
        return attrs
