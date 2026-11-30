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
