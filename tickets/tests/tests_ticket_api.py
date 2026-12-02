"""
Tests for the tickets API.
"""
import datetime

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from tickets.models import Sprint, Ticket

User = get_user_model()


class TicketApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com', password='x', name='Admin', is_staff=True
        )
        self.employee = User.objects.create_user(
            email='emp@test.com', password='x', name='Employee'
        )
        today = datetime.date.today()
        self.active = Sprint.objects.create(
            name='S1', start_date=today, end_date=today, created_by=self.admin
        )
        self.closed = Sprint.objects.create(
            name='S0', start_date=today, end_date=today, created_by=self.admin,
            status=Sprint.Status.CLOSED,
        )
        self.ticket = Ticket.objects.create(
            title='Existing', estimation=1, priority='low',
            assignee=self.employee, creator=self.admin,
        )
        self.list_url = '/api/tickets/'
        self.detail_url = f'/api/tickets/{self.ticket.id}/'
        self.valid = {
            'title': 'Fix login', 'description': 'details', 'estimation': 3,
            'priority': 'high', 'assignee': str(self.employee.id),
        }

    # --- authentication / authorization
    def test_unauthenticated_is_rejected(self):
        self.assertEqual(self.client.get(self.list_url).status_code, 401)

    def test_employee_can_read(self):
        self.client.force_authenticate(self.employee)
        self.assertEqual(self.client.get(self.list_url).status_code, 200)
        self.assertEqual(self.client.get(self.detail_url).status_code, 200)
        self.assertEqual(self.client.get(
            self.list_url + 'backlog/').status_code, 200)

    def test_employee_cannot_write(self):
        self.client.force_authenticate(self.employee)
        self.assertEqual(self.client.post(
            self.list_url, self.valid).status_code, 403)
        self.assertEqual(self.client.put(
            self.detail_url, self.valid).status_code, 403)
        self.assertEqual(self.client.patch(
            self.detail_url, {'title': 'x'}).status_code, 403)
        self.assertEqual(self.client.delete(self.detail_url).status_code, 403)

    def test_admin_full_crud(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post(self.list_url, self.valid)
        self.assertEqual(created.status_code, 201)
        url = f"/api/tickets/{created.data['id']}/"
        self.assertEqual(self.client.patch(
            url, {'priority': 'low'}).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)

    # --- creator
    def test_creator_is_set_from_authenticated_user(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(self.list_url, self.valid)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(str(response.data['creator']), str(self.admin.id))

    def test_creator_cannot_be_overwritten_by_client(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            self.list_url, {**self.valid, 'creator': str(self.employee.id)}
        )
        self.assertEqual(str(response.data['creator']), str(self.admin.id))
        patched = self.client.patch(
            self.detail_url, {'creator': str(self.employee.id)})
        self.assertEqual(str(patched.data['creator']), str(self.admin.id))

    # --- validation
    def test_assignee_is_optional(self):
        self.client.force_authenticate(self.admin)
        data = {k: v for k, v in self.valid.items() if k != 'assignee'}
        self.assertEqual(self.client.post(
            self.list_url, data).status_code, 201)

    def test_nonexistent_assignee_rejected(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            self.list_url, {**self.valid,
                            'assignee': '00000000-0000-0000-0000-000000000000'}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('assignee', response.data)

    def test_negative_estimation_rejected(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            self.list_url, {**self.valid, 'estimation': -1})
        self.assertEqual(response.status_code, 400)
        self.assertIn('estimation', response.data)

    def test_invalid_priority_rejected(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            self.list_url, {**self.valid, 'priority': 'urgent'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('priority', response.data)

    def test_missing_ticket_returns_404(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(
            '/api/tickets/00000000-0000-0000-0000-000000000000/')
        self.assertEqual(response.status_code, 404)

    # --- sprint / backlog
    def test_ticket_without_sprint_is_backlog(self):
        self.assertTrue(self.ticket.is_backlog)

    def test_cannot_create_ticket_in_closed_sprint(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            self.list_url, {**self.valid, 'sprint': str(self.closed.id)})
        self.assertEqual(response.status_code, 400)
        self.assertIn('sprint', response.data)

    def test_cannot_move_ticket_into_closed_sprint(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            self.detail_url, {'sprint': str(self.closed.id)})
        self.assertEqual(response.status_code, 400)

    def test_ticket_already_in_closed_sprint_stays_editable(self):
        ticket = Ticket.objects.create(
            title='Old', estimation=1, priority='low', creator=self.admin, sprint=self.closed
        )
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            f'/api/tickets/{ticket.id}/', {'title': 'Renamed'})
        self.assertEqual(response.status_code, 200)

    def test_admin_moves_ticket_between_backlog_and_sprint(self):
        self.client.force_authenticate(self.admin)
        to_sprint = self.client.patch(
            self.detail_url, {'sprint': str(self.active.id)})
        self.assertEqual(to_sprint.status_code, 200)
        back = self.client.patch(
            self.detail_url, {'sprint': None}, format='json')
        self.assertEqual(back.status_code, 200)
        self.assertIsNone(back.data['sprint'])

    def test_backlog_returns_only_tickets_without_sprint(self):
        Ticket.objects.create(
            title='In sprint', estimation=1, priority='low', creator=self.admin, sprint=self.active
        )
        self.client.force_authenticate(self.employee)
        response = self.client.get(self.list_url + 'backlog/')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['title'], 'Existing')

    def test_deleting_sprint_moves_tickets_to_backlog(self):
        ticket = Ticket.objects.create(
            title='In sprint', estimation=1, priority='low', creator=self.admin, sprint=self.active
        )
        self.active.delete()
        ticket.refresh_from_db()
        self.assertIsNone(ticket.sprint)

    # --- list / filters
    def test_list_is_paginated(self):
        self.client.force_authenticate(self.employee)
        response = self.client.get(self.list_url)
        self.assertIn('results', response.data)
        self.assertIn('count', response.data)

    def test_filters(self):
        Ticket.objects.create(
            title='High one', estimation=2, priority='high',
            assignee=self.admin, creator=self.admin, sprint=self.active,
        )
        self.client.force_authenticate(self.employee)
        self.assertEqual(self.client.get(
            self.list_url, {'priority': 'high'}).data['count'], 1)
        self.assertEqual(
            self.client.get(self.list_url, {'assignee': str(
                self.employee.id)}).data['count'], 1
        )
        self.assertEqual(
            self.client.get(self.list_url, {'sprint': str(
                self.active.id)}).data['count'], 1
        )

    def test_ticket_defaults_to_todo(self):
        ticket = Ticket.objects.create(
            title='New',
            estimation=1,
            priority='low',
            creator=self.admin
        )

        self.assertEqual(
            ticket.status,
            Ticket.Status.TODO
        )

    def test_ticket_default_priority(self):
        ticket = Ticket.objects.create(
            title='New',
            estimation=1,
            creator=self.admin
        )

        self.assertEqual(
            ticket.priority,
            Ticket.Priority.MEDIUM
        )

    def test_filter_done_status(self):
        self.ticket.status = Ticket.Status.DONE
        self.ticket.save()

        self.client.force_authenticate(self.employee)

        response = self.client.get(
            self.list_url,
            {'status': Ticket.Status.DONE}
        )

        self.assertEqual(response.data['count'], 1)

    def test_filter_returns_empty_result(self):
        self.client.force_authenticate(self.employee)

        response = self.client.get(
            self.list_url,
            {'priority': 'high'}
        )

        self.assertEqual(
            response.data['count'],
            0
        )

    def test_admin_can_assign_ticket_to_active_sprint(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            self.detail_url,
            {'sprint': str(self.active.id)}
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.sprint,
            self.active
        )

    def test_updating_ticket_does_not_change_creator(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            self.detail_url,
            {
                'title': 'Changed'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.creator,
            self.admin
        )

    def test_ticket_str(self):
        self.assertEqual(
            str(self.ticket),
            'Existing'
        )

    def test_ticket_is_backlog_false(self):
        self.ticket.sprint = self.active
        self.ticket.save()

        self.assertFalse(
            self.ticket.is_backlog
        )

    def test_ticket_can_be_moved_to_backlog(self):
        sprint = Sprint.objects.create(
            name='Sprint 1',
            start_date=datetime.date.today(),
            end_date=datetime.date.today() + datetime.timedelta(days=7),
            created_by=self.admin
        )
        self.ticket.sprint = sprint
        self.ticket.save()

        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/',
            {'sprint': None},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertIsNone(self.ticket.sprint)

    def test_ticket_creator_cannot_be_updated(self):
        other_user = User.objects.create_user(
            email='other@test.com',
            password='password123'
        )

        self.client.force_authenticate(self.admin)

        self.client.patch(
            f'/api/tickets/{self.ticket.id}/',
            {'creator': str(other_user.id)}
        )

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.creator,
            self.admin
        )

    def test_ticket_status_can_be_updated_to_done(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/',
            {'status': Ticket.Status.DONE}
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.status,
            Ticket.Status.DONE
        )

    def test_ticket_priority_can_be_updated(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/',
            {'priority': Ticket.Priority.HIGH}
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.priority,
            Ticket.Priority.HIGH
        )

    def test_backlog_endpoint_does_not_return_ticket_with_sprint(self):
        sprint = Sprint.objects.create(
            name='Sprint 1',
            start_date=datetime.date.today(),
            end_date=datetime.date.today() + datetime.timedelta(days=7),
            created_by=self.admin
        )

        self.ticket.sprint = sprint
        self.ticket.save()

        self.client.force_authenticate(self.employee)

        response = self.client.get(
            '/api/tickets/backlog/'
        )

        ids = {
            item['id']
            for item in response.data['results']
        }

        self.assertNotIn(
            str(self.ticket.id),
            ids
        )

    def test_delete_ticket_removes_ticket(self):
        ticket_id = self.ticket.id

        self.client.force_authenticate(self.admin)

        response = self.client.delete(
            f'/api/tickets/{ticket_id}/'
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Ticket.objects.filter(
                id=ticket_id
            ).exists()
        )

    def test_patch_title_only(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/',
            {
                'title': 'Updated Ticket Title'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.title,
            'Updated Ticket Title'
        )

    def test_patch_description_only(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/',
            {
                'description': 'New description'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.description,
            'New description'
        )

    def test_employee_cannot_delete_ticket(self):
        self.client.force_authenticate(self.employee)

        response = self.client.delete(
            f'/api/tickets/{self.ticket.id}/'
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_ticket_id_returns_404(self):
        self.client.force_authenticate(self.employee)

        response = self.client.get(
            '/api/tickets/00000000-0000-0000-0000-000000000000/'
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_can_change_assignee(self):
        new_assignee = User.objects.create_user(
            email='assignee@test.com',
            password='test123'
        )

        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/assignee_change/',
            {
                'assignee': str(new_assignee.id)
            }
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.assignee,
            new_assignee
        )

    def test_change_assignee_invalid_user_returns_400(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/assignee_change/',
            {
                'assignee':
                '00000000-0000-0000-0000-000000000000'
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_employee_cannot_change_assignee(self):
        user = User.objects.create_user(
            email='assignee@test.com',
            password='test123'
        )

        self.client.force_authenticate(self.employee)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/assignee_change/',
            {
                'assignee': str(user.id)
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_change_creator(self):
        new_creator = User.objects.create_user(
            email='creator@test.com',
            password='test123'
        )

        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/creator_change/',
            {
                'creator': str(new_creator.id)
            }
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.creator,
            new_creator
        )

    def test_change_creator_invalid_user_returns_400(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/creator_change/',
            {
                'creator':
                '00000000-0000-0000-0000-000000000000'
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_employee_cannot_change_creator(self):
        user = User.objects.create_user(
            email='creator@test.com',
            password='test123'
        )

        self.client.force_authenticate(self.employee)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/creator_change/',
            {
                'creator': str(user.id)
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_change_sprint(self):
        sprint = Sprint.objects.create(
            name='Sprint 2',
            start_date=datetime.date.today(),
            end_date=datetime.date.today() + datetime.timedelta(days=7),
            created_by=self.admin
        )

        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/sprint_change/',
            {
                'sprint': str(sprint.id)
            }
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.sprint,
            sprint
        )

    def test_admin_can_move_ticket_to_backlog_using_sprint_change(self):
        sprint = Sprint.objects.create(
            name='Sprint 2',
            start_date=datetime.date.today(),
            end_date=datetime.date.today() + datetime.timedelta(days=7),
            created_by=self.admin
        )

        self.ticket.sprint = sprint
        self.ticket.save()

        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/sprint_change/',
            {
                'sprint': None
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.ticket.refresh_from_db()

        self.assertIsNone(self.ticket.sprint)

    def test_change_sprint_invalid_sprint_returns_400(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/sprint_change/',
            {
                'sprint':
                '00000000-0000-0000-0000-000000000000'
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_employee_cannot_change_sprint(self):
        sprint = Sprint.objects.create(
            name='Sprint 2',
            start_date=datetime.date.today(),
            end_date=datetime.date.today() + datetime.timedelta(days=7),
            created_by=self.admin
        )

        self.client.force_authenticate(self.employee)

        response = self.client.patch(
            f'/api/tickets/{self.ticket.id}/sprint_change/',
            {
                'sprint': str(sprint.id)
            }
        )

        self.assertEqual(response.status_code, 403)
