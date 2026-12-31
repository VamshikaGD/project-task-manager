# TaskFlow

TaskFlow is a project management app for a small team. Admins plan projects and
assign work. Employees see and update only what belongs to them. The API checks
every permission; the pages only hide what a user cannot use.

- [Features](#features)
- [Roles and permissions](#roles-and-permissions)
- [Run with Docker](#run-with-docker)
- [Accounts and demo data](#accounts-and-demo-data)
- [Deploy on an Ubuntu server](#deploy-on-an-ubuntu-server)
- [Develop on Windows without Docker for the app](#develop-on-windows-without-docker-for-the-app)
- [How the main features work](#how-the-main-features-work)
- [API](#api)
- [Data model](#data-model)
- [Tests](#tests)
- [Project structure](#project-structure)

## Features

- Projects with Tasks, Board, Issues and Files tabs, and archive and restore.
- Kanban board with drag and drop. Status and card order are saved.
- Tasks with assignee, priority, due date, history, search and filters.
- Issues with severity, status, comments, @mentions and history.
- PNG, JPEG, WebP and PDF files on projects and tasks, with image previews.
- Notifications with an unread count, and announcements from admins.
- A dashboard for each role, and a day, week and month deadline calendar.
- Account management for admins, and profile and password changes for everyone.
- Light and dark themes. The pages also work on phones.

**Built with** React 19 and Vite, Python 3.13 and FastAPI, SQLAlchemy, and
PostgreSQL 16. Without a `DATABASE_URL` the backend uses a local SQLite file.

## Roles and permissions

**Project members** are all admins, plus employees with a task in that project.
Deactivated users cannot log in and are not members.

| Action | Admin | Employee |
| --- | --- | --- |
| Create, edit, archive, restore or delete projects | Yes | No |
| See projects | All | Projects where they have a task |
| Create, edit, assign or delete tasks | Yes | No |
| See tasks, task history and the calendar | All | Own tasks |
| Change a task's status or move its card | All | Own tasks |
| Raise and comment on issues | Yes | In their projects; can link only their own tasks |
| Assign issues | Yes, to any active person | No |
| Change an issue's status | Yes | Only if they are its assignee |
| Reopen a resolved or closed issue | Yes | Reporter or assignee |
| See and add files | All | Project files, and files of their own tasks |
| Delete a file | Yes | Own uploads they can still see |
| Send announcements | Yes | No |
| Read notifications | Own | Own |
| Manage accounts | Yes | No |

An issue can be assigned to somebody outside the project. That person can open
only that issue, and loses access when it is reassigned.

## Run with Docker

You need Git and Docker Desktop.

```powershell
git clone https://github.com/VamshikaGD/project-task-manager.git
cd project-task-manager
Copy-Item .env.example .env
```

Open `.env` and replace the values of `POSTGRES_PASSWORD` and `JWT_SECRET_KEY`
with long random text. Use only letters and numbers in the database password,
because it becomes part of an address. Then start the app and add the accounts:

```powershell
docker compose -f docker-compose.build.yml up --build -d
docker compose -f docker-compose.build.yml exec backend python -m app.seed
```

- App: `http://localhost:5173`
- API documentation: `http://localhost:8000/docs`

`docker compose -f docker-compose.build.yml down` stops the app. The database
and files are kept in Docker volumes. Adding `-v` **deletes** them.

| Setting in `.env` | Meaning |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Used when the database is first created. Changing the password here later does not change it in an existing database. |
| `JWT_SECRET_KEY` | Signs the login sessions. Changing it logs everyone out. |
| `COOKIE_SECURE` | `true` only when the app is opened with HTTPS |
| `CORS_ORIGINS` | Addresses of the app that may call the API, separated by commas |
| `VITE_API_URL` | Address of the API, as seen from the user's browser |
| `POSTGRES_HOST_PORT`, `BACKEND_HOST_PORT`, `FRONTEND_HOST_PORT` | Ports on your computer. If you change the last two, also change the two addresses above. |
| `POSTGRES_IMAGE`, `BACKEND_IMAGE`, `FRONTEND_IMAGE` | Docker image names |

`docker-compose.prod.yml` runs images that were already built and published,
instead of building them. It uses the same settings.

## Accounts and demo data

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@taskflow.local` | `AdminPass123!` |
| Employee | `asha@example.com` | `EmployeePass123!` |
| Employee | `ben@example.com` | `EmployeePass123!` |

There are two commands. Run them where the backend runs, as shown above:

- `python -m app.seed` creates the admin and 5 employees. If they exist, it
  **resets** their passwords, reactivates them and restores their roles.
- `python -m app.seed_demo` fills the app for a presentation: 22 employees, 14
  active and 4 archived projects, 123 tasks, 35 issues, notifications, four
  announcements and 14 sample files. It creates missing accounts and never
  changes existing data. All dates fit the day it runs. Running it again adds
  nothing while a demo project is still there.

There is no sign-up page. An admin creates accounts with **Create employee** and
**Create admin**. The email can be any text; it is only used to log in. Every
account needs a name and a designation, and passwords have at least 8 characters.

## Deploy on an Ubuntu server

These steps run TaskFlow for a demo on Ubuntu 22.04 or later, without HTTPS.
Replace `SERVER-IP` with the server's address everywhere.

**1. Install Docker and get the code**

```bash
sudo apt update
sudo apt install -y git docker.io docker-compose-v2 docker-buildx
git clone https://github.com/VamshikaGD/project-task-manager.git
cd project-task-manager
```

**2. Create `.env`**

```bash
cp .env.example .env
openssl rand -hex 32   # run it twice: once for each secret
nano .env
```

Change these lines and keep the others:

```text
POSTGRES_PASSWORD=first-random-value
JWT_SECRET_KEY=second-random-value
POSTGRES_HOST_PORT=127.0.0.1:5432
VITE_API_URL=http://SERVER-IP:8000
CORS_ORIGINS=http://SERVER-IP:5173
COOKIE_SECURE=false
```

- `VITE_API_URL` is where the browser finds the API. `localhost` would mean the
  visitor's own computer. It is built into the frontend, so run the build again
  after changing it.
- `CORS_ORIGINS` is the address people type to open the app. The browser blocks
  API calls from any other address. Write it without a `/` at the end.
- `COOKIE_SECURE` stays `false` because browsers do not save secure cookies from
  an `http://` address, so nobody could stay logged in. With HTTPS, set it to
  `true` and use `https://` in both addresses.
- `127.0.0.1:` keeps the database reachable only from the server itself. Docker
  ports can bypass the `ufw` firewall, so do not leave this out.

**3. Start the app and add demo data**

```bash
sudo docker compose -f docker-compose.build.yml up --build -d
sudo docker compose -f docker-compose.build.yml exec backend python -m app.seed_demo
```

Allow ports 5173 and 8000 in your provider's firewall, then open
`http://SERVER-IP:5173`.

The demo passwords are public. Log in as the admin and change that password in
**My profile** straight away, and do not run `app.seed` later, because it resets
it. The demo employees also have a public password, so deactivate those you do
not need. Without HTTPS, passwords and data are sent unencrypted, so use this
setup only for demos and never with real data.

**Update and logs**

```bash
git pull
sudo docker compose -f docker-compose.build.yml up --build -d
sudo docker compose -f docker-compose.build.yml ps
sudo docker compose -f docker-compose.build.yml logs -f --tail 100 backend
```

An update keeps the database and files. New tables and columns are added when
the backend starts.

## Develop on Windows without Docker for the app

Docker runs only the database here. You also need Python 3.13 and Node.js 20 or
later. First create `.env` as described in [Run with Docker](#run-with-docker),
then:

```powershell
docker compose -f docker-compose.build.yml up -d database
Copy-Item backend\.env.example backend\.env
```

In `backend\.env`, set a `JWT_SECRET_KEY`, and make the password in
`DATABASE_URL` the same as `POSTGRES_PASSWORD` in `.env`
(`postgresql+psycopg://taskflow:PASSWORD@localhost:5432/taskflow`). To use
SQLite instead, remove the `DATABASE_URL` line and skip the database command.

First terminal:

```powershell
cd backend
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --reload
```

Second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

An older local SQLite file cannot save the Review status. Delete
`backend/task_management.db` and run `python -m app.seed` again. PostgreSQL
databases are updated automatically.

## How the main features work

**Sessions.** Login sets two HttpOnly cookies, so page scripts cannot read them.
The access cookie lasts 15 minutes and is renewed automatically. The session
lasts 8 hours, or 30 days with **Remember me**. Logging out ends it on the
server, and changing a password ends the user's other sessions.

**Board.** The columns are To Do, In Progress, Review and Completed. A move sends
the new status and the card it was dropped in front of, and the API renumbers
the whole column. If a move is refused, the card goes back and an error is shown.

**Due dates.** "Due soon" means due within 3 days, and "Overdue" means the date
has passed. Completed tasks show neither. A new or changed due date cannot be
before today (UTC), but a task that is already overdue can still be edited.

**Issues.** The statuses are Open, In Progress, Resolved and Closed. Every change
is saved in the history. Members and the assignee can be mentioned with `@Name`.
Deleting a task keeps its issues and only removes the link.

**Files.** The limit is 10 MB. The API finds the type from the file's contents,
not its name. Files are stored under random names in `backend/storage/`, and can
only be downloaded through a route that checks permission. Deleting a project,
task or file also deletes the stored file.

**Notifications.** The bell refreshes every 30 seconds. Nobody is notified about
their own action.

| Event | Who is notified |
| --- | --- |
| Task assigned | The assignee |
| Task status changed | Admins and the assignee |
| Issue raised | Admins, its assignee and the assignee of the linked task |
| Issue assigned | The assignee |
| Mentioned in a comment | The mentioned person |
| Announcement | All active users, or the chosen people |

**Archived projects.** Archiving deletes nothing. Existing tasks keep their
status, assignee, due date and history, and can be viewed from the **Archived**
tab. The project, its tasks, issues and files are read-only, and the API answers
`409` to any change. Its tasks leave **My tasks**, the calendar and the
dashboards. Restoring the project makes everything editable again.

**Dashboards.** Admins see all active projects. Employees see only their own
tasks, notifications and assigned issues. Open issues are those with the status
Open or In Progress. In the team workload, 8 open tasks fill the bar: it is
green, amber from 5 and red from 8.

## API

The full documentation, with every field, is at `/docs` on the backend.
"Member" means a project member.

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | Public | Check that the API is running |
| POST | `/auth/login` | Public | Log in |
| POST | `/auth/switch-user` | Public | Log in as another account and end the current session |
| POST | `/auth/refresh` | Refresh cookie | Renew the session |
| POST | `/auth/logout` | Public | End the session and clear the cookies |
| GET, PATCH | `/auth/me` | Signed in | Read or change own profile |
| POST | `/auth/change-password` | Signed in | Change own password |
| GET, POST | `/employees` | Admin | List or create accounts |
| PATCH | `/employees/{id}` | Admin | Edit, change role, deactivate or reactivate |
| GET | `/projects` | Signed in | List own projects; `?archived=true` lists archived ones |
| POST | `/projects` | Admin | Create a project |
| GET | `/projects/{id}` | Member | Project with its tasks; employees get only their own |
| PATCH, DELETE | `/projects/{id}` | Admin | Edit or delete a project |
| POST | `/projects/{id}/archive` | Admin | Archive a project |
| POST | `/projects/{id}/restore` | Admin | Restore a project |
| GET | `/projects/{id}/members` | Member | Id and name of each member |
| GET | `/projects/{id}/tasks` | Member | List tasks, with `status`, `assignee_id`, `priority`, `search`, `sort_by` and `sort_order` |
| POST | `/projects/{id}/tasks` | Admin | Create a task |
| GET | `/tasks/{id}` | Admin or assignee | One task |
| PATCH | `/tasks/{id}` | Admin; assignee for status only | Edit a task |
| DELETE | `/tasks/{id}` | Admin | Delete a task |
| POST | `/tasks/{id}/move` | Admin or assignee | Move a card to a column and place |
| GET | `/tasks/{id}/activity` | Admin or assignee | Task history |
| GET | `/tasks/calendar` | Signed in | Tasks due between `from` and `to`; employees get only their own |
| GET, POST | `/projects/{id}/issues` | Member | List or raise issues |
| GET | `/issues/{id}` | Member or assignee | Issue with comments and history |
| PATCH | `/issues/{id}` | Admin; assignee for status only | Assign or change status |
| POST | `/issues/{id}/reopen` | Admin, reporter or assignee | Reopen a resolved or closed issue |
| POST | `/issues/{id}/comments` | Member or assignee | Add a comment |
| GET, POST | `/projects/{id}/attachments` | Member | List or upload project files |
| GET, POST | `/tasks/{id}/attachments` | Admin or assignee | List or upload task files |
| GET | `/attachments/{id}/download` | Same as the file's project or task | Download a file |
| DELETE | `/attachments/{id}` | Admin or uploader | Delete a file |
| GET | `/notifications` | Signed in | Own notifications, 50 at a time; `?before_id=` gives older ones |
| GET | `/notifications/unread-count` | Signed in | Number of own unread notifications |
| POST | `/notifications/{id}/read` | Owner | Mark one as read |
| POST | `/notifications/read-all` | Signed in | Mark all own as read |
| POST | `/notifications/announcements` | Admin | Send a message to everyone or to chosen people |
| GET | `/dashboard` | Signed in | Numbers for the user's role; `?today=YYYY-MM-DD` sets the date |

An upload sends the file itself as the request body, with its name in the
address: `POST /projects/5/attachments?name=photo.png`.

## Data model

```mermaid
erDiagram
    EMPLOYEES {
        int id PK
        string name
        string email UK
        string password_hash
        string role
        bool is_active
        string department
        string designation
        datetime created_at
    }
    AUTH_SESSIONS {
        string id PK
        int user_id FK
        string refresh_token_hash
        datetime expires_at
        datetime revoked_at
        datetime created_at
    }
    PROJECTS {
        int id PK
        string name
        string description
        datetime created_at
        datetime archived_at
        int archived_by FK
    }
    TASKS {
        int id PK
        int project_id FK
        int assignee_id FK
        string title
        string description
        string status
        string priority
        int position
        date due_date
        datetime created_at
        datetime updated_at
    }
    TASK_ACTIVITIES {
        int id PK
        int task_id FK
        string action
        string details
        datetime created_at
    }
    ISSUES {
        int id PK
        int project_id FK
        int task_id FK
        int reporter_id FK
        int assignee_id FK
        string title
        string description
        string severity
        string status
        datetime created_at
        datetime updated_at
    }
    ISSUE_COMMENTS {
        int id PK
        int issue_id FK
        int author_id FK
        string body
        datetime created_at
    }
    ISSUE_ACTIVITIES {
        int id PK
        int issue_id FK
        int actor_id FK
        string details
        datetime created_at
    }
    ATTACHMENTS {
        int id PK
        int project_id FK
        int task_id FK
        int uploader_id FK
        string name
        string content_type
        int size
        string storage_key UK
        datetime created_at
    }
    NOTIFICATIONS {
        int id PK
        int user_id FK
        string message
        string link
        datetime read_at
        datetime created_at
    }
    EMPLOYEES ||--o{ AUTH_SESSIONS : owns
    EMPLOYEES ||--o{ NOTIFICATIONS : receives
    EMPLOYEES |o--o{ PROJECTS : archived
    EMPLOYEES |o--o{ TASKS : assigned
    EMPLOYEES ||--o{ ISSUES : reports
    EMPLOYEES |o--o{ ISSUES : assigned
    EMPLOYEES ||--o{ ISSUE_COMMENTS : writes
    EMPLOYEES ||--o{ ISSUE_ACTIVITIES : makes
    EMPLOYEES ||--o{ ATTACHMENTS : uploads
    PROJECTS ||--o{ TASKS : contains
    PROJECTS ||--o{ ISSUES : contains
    PROJECTS ||--o{ ATTACHMENTS : has
    TASKS ||--o{ TASK_ACTIVITIES : records
    TASKS |o--o{ ISSUES : linked
    TASKS |o--o{ ATTACHMENTS : has
    ISSUES ||--o{ ISSUE_COMMENTS : has
    ISSUES ||--o{ ISSUE_ACTIVITIES : records
```

`employees` also has an unused `profile_picture` column, kept so that old data
is not lost.

## Tests

**Backend.** The tests use a temporary database in memory, never your own data:

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest
```

They cover login and sessions, permissions for both roles, archived projects,
the board, issues, files, notifications, the dashboards and the demo data.

**Pull requests.** GitHub Actions runs the backend tests and the frontend build
on every pull request into `develop` or `main`.

**Postman.** Import the two files in `postman/`, or run them with Newman while
the backend is running:

```powershell
npx --yes newman run postman\Project_Task_Management.postman_collection.json -e postman\Project_Task_Management.postman_environment.json
```

The collection logs in as the demo admin, so run `app.seed` or `app.seed_demo`
first. It creates its own projects, files and accounts. At the end it deletes the
projects and files, and deactivates the accounts. Use a test database, because
other admins get notifications about its tasks and issues.

## Project structure

```text
backend/app/
  models/        Database tables
  schemas/       Checks for request and response data
  routers/       API routes and permission checks
  services/      Rules and database work
  security.py    Passwords, sessions and roles
  storage.py     Saves and deletes attached files
  database.py    Connection, and updates for older databases
  seed.py        Demo accounts
  seed_demo.py   Demo data, with its content in demo_data.py
backend/tests/   Backend tests
frontend/src/
  api/           Calls to the API
  context/       Signed in user and pop-up messages
  components/    Shared parts, such as the board, forms and charts
  pages/         One file for each page
postman/         API collection and environment
```

`.env` files, local databases, uploaded files, virtual environments and build
files are ignored by Git.
