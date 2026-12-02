# API Documentation — Ticket Management System

## Authentication

All protected endpoints require a Django REST Framework (DRF) authentication token sent in the `Authorization` HTTP header:

```http
Authorization: Token <your-token-key>
```

To obtain a token, send a `POST` request to `/api/users/login/` with valid user credentials.

---

## 1. Users (`/api/users/`)

| Method | Endpoint | Description | Access |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/users/register/` | Register a new employee account (`role = Employee`) | Public (`AllowAny`) |
| `POST` | `/api/users/login/` | Authenticate with `email` & `password` and obtain an auth token (rate-limited: `5/min`) | Public (`AllowAny`) |
| `POST` | `/api/users/logout/` | Invalidate and delete the current user's auth token | Authenticated |
| `GET` | `/api/users/me/` | Retrieve the currently authenticated user's profile | Authenticated |
| `PUT` | `/api/users/me/` | Full update of the current user's profile | Authenticated |
| `PATCH` | `/api/users/me/` | Partial update of the current user's profile (`name`, `email`, `password`) | Authenticated |
| `GET` | `/api/users/all/` | List all users (paginated) | Admin / Superuser |
| `PATCH` | `/api/users/{id}/promote/` | Promote an employee to `Admin` | Superuser only |
| `PATCH` | `/api/users/{id}/demote/` | Demote an `Admin` to `Employee` | Superuser only |
| `PATCH` | `/api/users/{id}/deactivate/` | Deactivate a user account (`is_active = False`) | Superuser only |

---

## 2. Tickets (`/api/tickets/`)

| Method | Endpoint | Description | Access |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/tickets/` | List all tickets | Authenticated |
| `POST` | `/api/tickets/` | Create a new ticket | Authenticated |
| `GET` | `/api/tickets/{id}/` | Retrieve details of a specific ticket | Authenticated |
| `PUT` | `/api/tickets/{id}/` | Full update of a ticket | Authenticated |
| `PATCH` | `/api/tickets/{id}/` | Partial update of a ticket | Authenticated |
| `DELETE` | `/api/tickets/{id}/` | Delete a ticket | Admin / Superuser |
| `PATCH` | `/api/tickets/{id}/assignee_change/` | Reassign a ticket to another user | Admin / Superuser |
| `PATCH` | `/api/tickets/{id}/creator_change/` | Change the creator of a ticket | Admin / Superuser |
| `PATCH` | `/api/tickets/{id}/sprint_change/` | Move a ticket to a different sprint (or backlog) | Admin / Superuser |
| `GET` | `/api/tickets/backlog/` | List all tickets not assigned to any sprint (backlog) | Authenticated |
| `GET` | `/api/tickets/user/{user_id}/` | List all tickets assigned to a specific user | Authenticated |

---

## 3. Sprints (`/api/sprints/`)

| Method | Endpoint | Description | Access |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/sprints/` | List all sprints | Authenticated |
| `POST` | `/api/sprints/` | Create a new sprint | Admin / Superuser |
| `GET` | `/api/sprints/{id}/` | Retrieve details of a specific sprint | Authenticated |
| `PUT` | `/api/sprints/{id}/` | Full update of a sprint | Admin / Superuser |
| `PATCH` | `/api/sprints/{id}/` | Partial update of a sprint | Admin / Superuser |
| `DELETE` | `/api/sprints/{id}/` | Delete a sprint | Admin / Superuser |
| `POST` | `/api/sprints/{id}/close/` | Close an active sprint | Admin / Superuser |
| `GET` | `/api/sprints/{id}/tickets/` | List all tickets belonging to a specific sprint | Authenticated |

---

## 4. OpenAPI Schema & Interactive Docs

| Method | Endpoint | Description | Access |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/schema/` | Download the raw OpenAPI 3.0 YAML/JSON schema | Public / Authenticated