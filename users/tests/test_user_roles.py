"""
Tests for the users' roles.
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status


class UserRolesTest(TestCase):
    """
    Test User Roles Logic.
    """
    def setUp(self):
        self.superuser = get_user_model().objects.create_superuser(
            email='superuser@example.com',
            password='superuser123',
            name='Super User'
        )

        self.employee = get_user_model().objects.create_user(
            email='employee@example.com',
            password='testpass123',
            name='Regular Employee',
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.superuser)

    def test_promote_employee(self):
        """
        Test promoting employee to an admin by superuser.
        """
        url = reverse('users:promote', args=[self.employee.id])

        response = self.client.patch(url)

        self.employee.refresh_from_db()

        self.assertTrue(self.employee.is_staff)
        self.assertEqual(self.employee.role, 'Admin')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_demote_employee(self):
        """
        Test demoting admin to an employee by superuser.
        """
        url = reverse('users:demote', args=[self.employee.id])

        response = self.client.patch(url)

        self.employee.refresh_from_db()

        self.assertFalse(self.employee.is_staff)
        self.assertEqual(self.employee.role, 'Employee')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_demote_superuser_fails(self):
        """
        Test demoting superuser fails.
        """
        url = reverse('users:demote', args=[self.superuser.id])
        response = self.client.patch(url)

        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_staff)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthorized_role_change_fails(self):
        """
        Test employee cannot change roles via /promote/
        """
        self.client.force_authenticate(user=self.employee)

        url = reverse('users:promote', args=[self.employee.id])
        response = self.client.patch(url)

        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_staff)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


    def test_patch_me_ignores_privilege_escalation_fields(self):
        """
        Test that employees cannot elevate their own role via PATCH /me/.
        """
        self.client.force_authenticate(user=self.employee)

        payload = {
            'is_staff': True,
            'role': 'Admin',
        }
        res = self.client.patch(reverse('users:me'), payload)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_staff)
        self.assertEqual(self.employee.role, 'Employee')
        self.assertEqual(res.data['role'], 'Employee')


from rest_framework.authtoken.models import Token


class DeactivateUserApiTests(TestCase):
    """
    Test user deactivation endpoint and security guards.
    """

    def setUp(self):
        self.superuser = get_user_model().objects.create_superuser(
            email='superuser@example.com',
            password='testpass123',
            name='Super User',
        )

        self.admin = get_user_model().objects.create_admin(
            email='admin@example.com',
            password='testpassword123',
            name='Admin User'
        )

        self.employee = get_user_model().objects.create_user(
            email='employee@example.com',
            password='testpassword123',
            name='Employee User',
        )

        self.client = APIClient()


    def test_superuser_can_deactivate_regular_user(self):
        """
        Test superuser can deactivate an employee or admin account.
        """
        self.client.force_authenticate(user=self.superuser)
        url = reverse('users:deactivate', args=[self.employee.id])

        res = self.client.patch(url)

        self.employee.refresh_from_db()
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(self.employee.is_active)

    def test_deactivate_superuser_fails(self):
        """
        Test superusers cannot be deactivated (400 Bad Request).
        """
        self.client.force_authenticate(user=self.superuser)
        url = reverse('users:deactivate', args=[self.superuser.id])

        res = self.client.patch(url)

        self.superuser.refresh_from_db()
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(self.superuser.is_active)

    def test_non_superuser_cannot_deactivate_user(self):
        """
        Test regular Admins and Employees receive 403 Forbidden.
        """
        for caller in (self.admin, self.employee):
            with self.subTest(caller=caller.email):
                self.client.force_authenticate(user=caller)
                url = reverse('users:deactivate', args=[self.employee.id])

                res = self.client.patch(url)

                self.employee.refresh_from_db()
                self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
                self.assertTrue(self.employee.is_active)

    def test_deactivated_user_existing_token_is_rejected(self):
        """
        Test an existing auth token stops working once user is deactivated.
        """
        token = Token.objects.create(user=self.employee)

        self.client.force_authenticate(user=self.superuser)
        deactivate_url = reverse('users:deactivate', args=[self.employee.id])
        deactivate_res = self.client.patch(deactivate_url)
        self.assertEqual(deactivate_res.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')

        me_res = self.client.get(reverse('users:me'))
        self.assertEqual(me_res.status_code, status.HTTP_401_UNAUTHORIZED)
