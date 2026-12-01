"""
Tests for the sprints API.
"""
import datetime

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from tickets.models import Sprint, Ticket

User = get_user_model()

class SprintApiTests(APITestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='x',
            name='Admin',
            is_staff=True
        )

        self.employee = User.objects.create_user(
            email='employee@test.com',
            password='x',
            name='Employee'
        )

        today = datetime.date.today()

        self.sprint = Sprint.objects.create(
            name='Sprint 1',
            description='First sprint',
            start_date=today,
            end_date=today + datetime.timedelta(days=14),
            created_by=self.admin
        )

        self.list_url = '/api/sprints/'
        self.detail_url = f'/api/sprints/{self.sprint.id}/'

        self.valid = {
            'name': 'Sprint 2',
            'description': 'New sprint',
            'start_date': str(today + datetime.timedelta(days=15)),
            'end_date': str(today + datetime.timedelta(days=29)),
            'status': Sprint.Status.ACTIVE
        }

    # --- authentication

    def test_unauthenticated_is_rejected(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            401
        )

    # --- authorization

    def test_employee_can_read(self):
        self.client.force_authenticate(
            self.employee
        )

        self.assertEqual(
            self.client.get(self.list_url).status_code,
            200
        )

        self.assertEqual(
            self.client.get(self.detail_url).status_code,
            200
        )

    def test_employee_cannot_create(self):
        self.client.force_authenticate(
            self.employee
        )

        self.assertEqual(
            self.client.post(
                self.list_url,
                self.valid
            ).status_code,
            403
        )

    def test_employee_cannot_update(self):
        self.client.force_authenticate(
            self.employee
        )

        self.assertEqual(
            self.client.patch(
                self.detail_url,
                {'name': 'Changed'}
            ).status_code,
            403
        )

    def test_employee_cannot_delete(self):
        self.client.force_authenticate(
            self.employee
        )

        self.assertEqual(
            self.client.delete(
                self.detail_url
            ).status_code,
            403
        )

    # --- CRUD

    def test_admin_can_create_sprint(self):
        self.client.force_authenticate(
            self.admin
        )

        response = self.client.post(
            self.list_url,
            self.valid
        )

        self.assertEqual(
            response.status_code,
            201
        )

    def test_admin_can_update_sprint(self):
        self.client.force_authenticate(
            self.admin
        )

        response = self.client.patch(
            self.detail_url,
            {'name': 'Updated Sprint'}
        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_admin_can_delete_sprint(self):
        self.client.force_authenticate(
            self.admin
        )

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            204
        )

    # --- creator

    def test_creator_is_set_from_authenticated_user(self):
        self.client.force_authenticate(
            self.admin
        )

        response = self.client.post(
            self.list_url,
            self.valid
        )

        self.assertEqual(
            str(response.data['created_by']),
            str(self.admin.id)
        )

    def test_creator_cannot_be_overwritten(self):
        self.client.force_authenticate(
            self.admin
        )

        response = self.client.post(
            self.list_url,
            {
                **self.valid,
                'created_by': str(self.employee.id)
            }
        )

        self.assertEqual(
            str(response.data['created_by']),
            str(self.admin.id)
        )

    # --- validation

    def test_invalid_dates_rejected(self):
        self.client.force_authenticate(
            self.admin
        )

        response = self.client.post(
            self.list_url,
            {
                **self.valid,
                'start_date': '2026-12-20',
                'end_date': '2026-12-01'
            }
        )

        self.assertEqual(
            response.status_code,
            400
        )

    # --- filters

    def test_filter_by_status(self):
        Sprint.objects.create(
            name='Closed Sprint',
            start_date=datetime.date.today(),
            end_date=datetime.date.today() + datetime.timedelta(days=14),
            created_by=self.admin,
            status=Sprint.Status.CLOSED
        )

        self.client.force_authenticate(
            self.employee
        )

        response = self.client.get(
            self.list_url,
            {'status': Sprint.Status.CLOSED}
        )

        self.assertEqual(
            response.data['count'],
            1
        )

    # --- pagination

    def test_list_is_paginated(self):
        self.client.force_authenticate(
            self.employee
        )

        response = self.client.get(
            self.list_url
        )

        self.assertIn(
            'results',
            response.data
        )

        self.assertIn(
            'count',
            response.data
        )

    def test_filter_by_created_by(self):
        other_admin = User.objects.create_user(
            email='other@test.com',
            password='x',
            name='Other',
            is_staff=True
        )

        Sprint.objects.create(
            name='Other Sprint',
            start_date=datetime.date.today(),
            end_date=datetime.date.today(),
            created_by=other_admin
        )

        self.client.force_authenticate(self.employee)

        response = self.client.get(
            self.list_url,
            {'created_by': str(other_admin.id)}
        )

        self.assertEqual(response.data['count'], 1)

    def test_missing_sprint_returns_404(self):
        self.client.force_authenticate(self.employee)

        response = self.client.get(
            '/api/sprints/00000000-0000-0000-0000-000000000000/'
        )

        self.assertEqual(response.status_code, 404)

    def test_new_sprint_defaults_to_active(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            self.list_url,
            {
                'name': 'New Sprint',
                'description': '',
                'start_date': '2026-12-01',
                'end_date': '2026-12-15'
            }
        )

        self.assertEqual(
            response.data['status'],
            Sprint.Status.ACTIVE
        )

    def test_patch_description(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            self.detail_url,
            {'description': 'Updated'}
        )

        self.assertEqual(response.status_code, 200)

        self.sprint.refresh_from_db()

        self.assertEqual(
            self.sprint.description,
            'Updated'
        )

    def test_sprint_str(self):
        self.assertEqual(
            str(self.sprint),
            'Sprint 1'
        )

    def test_sprint_ordering(self):
        older = Sprint.objects.create(
            name='Older',
            start_date=datetime.date.today(),
            end_date=datetime.date.today(),
            created_by=self.admin
        )

        newer = Sprint.objects.create(
            name='Newer',
            start_date=datetime.date.today(),
            end_date=datetime.date.today(),
            created_by=self.admin
        )

        self.assertEqual(
            Sprint.objects.first(),
            newer
        )

    def test_close_sprint_changes_status(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            f'/api/sprints/{self.sprint.id}/close/'
        )

        self.assertEqual(response.status_code, 200)

        self.sprint.refresh_from_db()

        self.assertEqual(
            self.sprint.status,
            Sprint.Status.CLOSED
        )

    def test_close_sprint_preserves_ticket_count(self):
        for i in range(3):
            Ticket.objects.create(
                title=f'T{i}',
                estimation=1,
                priority='low',
                creator=self.admin,
                sprint=self.sprint
            )

        before = self.sprint.tickets.count()

        self.client.force_authenticate(self.admin)

        self.client.post(
            f'/api/sprints/{self.sprint.id}/close/'
        )

        self.assertEqual(
            self.sprint.tickets.count(),
            before
        )


    def test_sprint_tickets_endpoint_returns_only_sprint_tickets(self):
        sprint_ticket = Ticket.objects.create(
            title='Sprint Ticket',
            estimation=1,
            priority='low',
            creator=self.admin,
            sprint=self.sprint
        )

        Ticket.objects.create(
            title='Backlog Ticket',
            estimation=1,
            priority='low',
            creator=self.admin
        )

        self.client.force_authenticate(self.employee)

        response = self.client.get(
            f'/api/sprints/{self.sprint.id}/tickets/'
        )

        returned_ids = {
            item['id']
            for item in response.data['results']
        }

        self.assertIn(str(sprint_ticket.id), returned_ids)
        self.assertEqual(len(returned_ids), 1)


    def test_sprint_tickets_endpoint_empty(self):
        self.client.force_authenticate(self.employee)

        response = self.client.get(
            f'/api/sprints/{self.sprint.id}/tickets/'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 0)


    def test_close_endpoint_is_idempotent(self):
        self.client.force_authenticate(self.admin)

        self.client.post(
            f'/api/sprints/{self.sprint.id}/close/'
        )

        response = self.client.post(
            f'/api/sprints/{self.sprint.id}/close/'
        )

        self.sprint.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.sprint.status,
            Sprint.Status.CLOSED
        )


    def test_patch_description_only(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/sprints/{self.sprint.id}/',
            {
                'description': 'Updated description'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.sprint.refresh_from_db()

        self.assertEqual(
            self.sprint.description,
            'Updated description'
        )


    def test_patch_does_not_change_creator(self):
        creator = self.sprint.created_by

        self.client.force_authenticate(self.admin)

        self.client.patch(
            f'/api/sprints/{self.sprint.id}/',
            {
                'name': 'Updated Sprint'
            }
        )

        self.sprint.refresh_from_db()

        self.assertEqual(
            self.sprint.created_by,
            creator
        )


    def test_filter_closed_sprints_only(self):
        self.sprint.status = Sprint.Status.CLOSED
        self.sprint.save()

        Sprint.objects.create(
            name='Active Sprint',
            start_date=self.sprint.start_date,
            end_date=self.sprint.end_date,
            created_by=self.admin
        )

        self.client.force_authenticate(self.employee)

        response = self.client.get(
            '/api/sprints/?status=CLOSED'
        )

        for sprint in response.data['results']:
            self.assertEqual(
                sprint['status'],
                Sprint.Status.CLOSED
            )


    def test_patch_name_does_not_change_dates(self):
        start_date = self.sprint.start_date
        end_date = self.sprint.end_date

        self.client.force_authenticate(self.admin)

        self.client.patch(
            f'/api/sprints/{self.sprint.id}/',
            {
                'name': 'Changed Name'
            }
        )

        self.sprint.refresh_from_db()

        self.assertEqual(
            self.sprint.start_date,
            start_date
        )

        self.assertEqual(
            self.sprint.end_date,
            end_date
        )


    def test_invalid_sprint_tickets_endpoint_returns_404(self):
        self.client.force_authenticate(self.employee)

        response = self.client.get(
            '/api/sprints/00000000-0000-0000-0000-000000000000/tickets/'
        )

        self.assertEqual(response.status_code, 404)