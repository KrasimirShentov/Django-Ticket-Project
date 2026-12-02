# Ticket Management System

---

## Tech Stack

* **Backend:** Python, Django, Django REST Framework
* **Database:** PostgreSQL
* **Authentication:** DRF Token Authentication
* **Testing:** Django Testing Framework
* **API Docs:** `drf-spectacular` (Swagger UI)

---

## Prerequisites

* Python 3.11  or higher
* PostgreSQL 17 or higher
* `pip` and `venv`

---

## 1. Installation

1. **Clone the repository:**
    ```bash
    git clone https://github.com/KrasimirShentov/Django-Ticket-Project.git

    cd Django-Ticket-Project
    ```

2. **Create and activate a virtual environment:**

    *Linux / macOS*
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

    *Windows (PowerShell)*
    ```bash
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    ```

3. **Install dependencies:**
    ```bash
    pip install --upgrade pip
    pip install -r requirements.txt
    ```

---

## 2. Database Setup (PostgreSQL)

1. **Configure environment variables:**
    Create a `.env` file in the project root and look at the `.env.example` file.

2. **Database creation:**
    Create database with name matching the one in your `.env` file

3. **Migrations & superuser creation:**
    - Apply database migrations:
    ```bash
    python manage.py migrate
    ```

    - Create an initial superuser
    ```bash
    python manage.py createsuperuser
    ```

---

## 3. Starting the Application

1. *(Optional)* **Run tests:**
    ```bash
    python manage.py test
    ```

2. **Start the local development server:**
    ```bash
    python manage.py runserver
    ```
