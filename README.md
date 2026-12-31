# TaskFlow

TaskFlow is a React and FastAPI project management app with role-aware admin and employee workspaces. FastAPI enforces authorization on protected APIs; the frontend also guards pages and changes navigation by role.

## Features

- Email-and-password authentication with HttpOnly cookie sessions.
- Admin and employee roles enforced by backend dependencies and resource ownership checks.
- Project and task management, assignment, task status changes, filtering, and progress on project cards.
- Four column Kanban board with drag and drop. Status and card order are saved.
- Overdue and due soon labels on tasks.
- Issues with severity, status, comments, @mentions and history.
- File attachments on projects and tasks, with image previews.
- Notifications for task and issue changes, with an unread count.
- Announcements from admins to everyone or to chosen people.
- Project archive and restore, with a separate Archived tab.
- Admin dashboard with totals, tasks by status, open issues by severity, project
  progress and team workload.
- Employee dashboard with own totals, progress, deadlines, assigned issues and
  recent notifications.
- Employee task list scoped to the signed in employee.
- Day, week, and month deadline calendar; task activity history.
- Admin employee account creation, role management, and account deactivation.
- Self service profile edits and password changes.
- Light and dark themes, saved in the browser, and pop-up messages for success and errors.
- PostgreSQL support, with SQLite available for quick local exploration.
- OpenAPI documentation, Postman collection, and automated role/auth checks.

## Technology

- Frontend: React 19, Vite, JavaScript, CSS
- Backend: Python, FastAPI, SQLAlchemy, Pydantic
- Database: PostgreSQL (recommended), SQLite (local fallback)
- Authentication: email text plus password lookup with HS256 JWTs in HttpOnly cookies
- API workflow: Postman; automated checks: pytest

## Run the complete app with Docker

Install Docker Desktop, then copy `.env.example` to `.env` and set the
database password and JWT secret. Build and run the local images with:

```powershell
Copy-Item .env.example .env
docker compose --env-file .env -f docker-compose.build.yml up --build
```

Open `http://localhost:5173`. The API is available at
`http://localhost:8000`, and its documentation is at
`http://localhost:8000/docs`.

PostgreSQL data and attached files are stored in Docker volumes, so they
survive a container rebuild. To create
demo accounts in the Docker backend:

```powershell
docker compose --env-file .env -f docker-compose.build.yml exec backend python -m app.seed
```

To fill the app with demo data for a presentation, run this instead:

```powershell
docker compose --env-file .env -f docker-compose.build.yml exec backend python -m app.seed_demo
```

See [Demo data](#demo-data) for what it adds.

For production, build and publish the backend and frontend images, set
`BACKEND_IMAGE` and `FRONTEND_IMAGE` to those image references in `.env`, and
set `VITE_API_URL`, `CORS_ORIGINS`, and `COOKIE_SECURE=true` for the deployment.
The frontend API URL is baked into the frontend image at build time. Start the
production stack with:

```powershell
docker compose --env-file .env -f docker-compose.prod.yml up -d
```

Stop the local stack with `docker compose --env-file .env -f docker-compose.build.yml down`.
Add `-v` only when you also want to delete the PostgreSQL, uploads, and file storage volumes.

## Start with PostgreSQL on Windows

Install Python 3.13+, Node.js 20+, Git, and Docker Desktop. From the project root, start PostgreSQL and create the backend environment file:

```powershell
docker compose --env-file .env -f docker-compose.build.yml up -d database
Copy-Item backend\.env.example backend\.env
```

Edit `backend\.env` and replace `JWT_SECRET_KEY` with a long random secret. The compose file uses the root `.env` database settings.

In the first VS Code terminal:

```powershell
cd backend
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --reload
```

In a second VS Code terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. FastAPI docs are at `http://localhost:8000/docs`.

To use SQLite locally, omit `DATABASE_URL` (the default is `backend/task_management.db`). Keep a stable `JWT_SECRET_KEY` in `backend/.env` so sessions survive API restarts. Set `COOKIE_SECURE=true` behind HTTPS.

## Accounts

Run `python -m app.seed` from `backend` to create demo accounts. The email
field accepts any text, so it does not need to be a real or existing address:

| Role | Email text | Password |
| --- | --- | --- |
| Admin | `admin@taskflow.local` | `AdminPass123!` |
| Employee | `asha@example.com` | `EmployeePass123!` |
| Employee | `ben@example.com` | `EmployeePass123!` |

The login screen only accepts an existing account. An existing Admin creates
Employee or Admin accounts from the **Create employee** and **Create admin**
workspace pages. The entered email and password are saved and can be used to
sign in later.

## Demo data

`python -m app.seed_demo` fills the app for a presentation:

- the demo admin and 10 demo employees, in different departments
- 6 active and 2 archived projects with 51 tasks
- 15 issues with comments, mentions and history
- read and unread notifications, two announcements and 6 sample PNG and PDF files

All dates are relative to the day it runs. It only adds data: existing accounts,
passwords, projects and tasks are never changed. Running it again adds nothing
while a demo project is still there. All new employees use the demo employee
password above.

Run it in the same place as the backend, because the sample files are saved in
that backend's storage. The passwords are public, so do not run it in production.

## Authorization rules

Admins can manage projects, employees, assignments, and tasks. Employees can see only projects that contain tasks assigned to them, and only their own tasks, task history, calendar entries, and dashboard counts. Employee task updates accept only `status` and board moves; the API rejects assignment, due date, priority, task deletion, project changes, employee listing, and account creation by employees.

The frontend stores no token in local storage. Login sets HttpOnly access and
refresh cookies. Refresh rotates the refresh token and checks a revocable
server-side session. Switch User accepts another email text before replacing
the current session. An employee who opens the admin dashboard link is sent to
the employee dashboard. Other forbidden role pages show an access denied
screen, and unauthenticated navigation returns to login.

Every account needs a name and a designation. Users without a designation are
asked to add one after login. New passwords must have at least 8 characters,
both when an admin creates an account and when users change their own. Users
must enter their current password to change it.

## Kanban board

The columns are To Do, In Progress, Review, and Completed. Admins can move any
card. Employees see and move only their own. A move sends the new status and
the card it was dropped in front of. The API then renumbers the whole column,
so cards hidden by a filter keep their order. If a move is refused, the card
goes back and an error is shown.

"Due soon" means due within 3 days, and "Overdue" means the due date has
passed. Completed tasks show neither.

A new or changed due date cannot be before today. A task that is already
overdue can still be edited, moved, and completed. The date picker uses your
local date and the API uses the UTC date.

Existing PostgreSQL databases are updated at startup without changing any task
status. An older local SQLite database cannot save the Review status: stop the
backend, delete `backend/task_management.db`, and run `python -m app.seed`.

## Issues

Each project page has Tasks, Board, Issues, and Files tabs. Project members are all
admins, plus employees with a task in that project. Deactivated users are not
members. `get_project_members()` in `project_service.py` is the only place that
decides this.

- Members can view, raise, and comment on issues. An employee can link an issue
  only to their own tasks. The linked task must be in the same project, and its
  title is hidden from employees it does not belong to.
- Only admins assign issues. They can choose any active employee or admin.
- An assignee from outside the project can open only that issue: view, comment,
  change its status, and reopen it. They cannot see the project, its tasks,
  board, member list, or other issues. If the issue is reassigned, they lose
  access. `can_open_issue()` in `issue_service.py` is the only place that
  decides who can open an issue.
- Admins and the assignee change the status: Open, In Progress, Resolved, or
  Closed. The reporter can also reopen a resolved or closed issue.
- The project members and the issue's assignee can be mentioned. Typing `@` in a
  comment lists them. The API gives employees only the id and name of each
  member. An outside assignee gets no list, but can type `@` and a full name.
  Comments are shown as plain text.
- Every change is saved in the issue history.
- Deleting a task keeps its issues and only removes the link. Deleting a
  project deletes its issues.

## Files

- Files can be added to a project in its **Files** tab, or to a task with its
  **Files** button on the **Tasks** tab.
- PNG, JPEG, WebP, and PDF files up to 10 MB are allowed. The API finds the type
  from the file's first bytes, not from its name, and stops reading a file once
  it passes the limit.
- All project members see project files. A task's files are seen only by admins
  and the task's assignee, so they follow the task when it is reassigned.
  Outside issue assignees get no files.
- The uploader or an admin can delete a file, while they can still see it.
- Files are stored in `backend/storage/` under random names. The original name
  is only shown as text. Files leave the API only through the download route,
  which checks permission.
- Deleting a task or project also deletes its stored files.

## Notifications

- An employee is notified when a task is assigned or reassigned to them.
- Admins and the assignee are notified when a task's status changes, whether
  the task was edited or its card was moved.
- When an issue is raised, only the admins, its assignee, and the assignee of
  the linked task are notified.
- A user is notified when an issue is assigned to them or when a comment
  mentions them.
- Admins can send an announcement of up to 300 characters from the
  notifications page, to everyone or to chosen people. Everyone means all active
  users except the sender. Opening an announcement only marks it as read.
- Nobody is notified about their own action, and deactivated users get nothing.
- The bell and the notifications page refresh every 30 seconds.
- Opening a notification goes to its project or issue and marks it as read. Users can
  only see and change their own notifications.

## Archived projects

Only admins can archive or restore a project. Archiving deletes nothing:

- Existing tasks keep their status, assignee, due date and history.
- The project and its tasks can still be viewed from the **Archived** tab.
  Employees see only their own tasks there, as in active projects.
- The project is read-only. The API answers `409` to any attempt to edit or
  delete it, to add, change or delete its tasks, or to raise, change or comment
  on its issues, or to add or delete files. Issues can still be viewed, and
  files can still be viewed and downloaded.
- The project leaves the active list, and its tasks leave **My tasks** and the
  calendar. The dashboard leaves out the project, its tasks and its issues.
- Restoring the project makes everything editable again, exactly as it was.

## Dashboards

`GET /dashboard` returns different data for each role. The API decides this, not
the page.

- **Admin:** all active projects. Open issues are those with the status Open or
  In Progress. Workload lists every active person: 8 open tasks fill the bar,
  which is green, amber from 5 and red from 8.
- **Employee:** only their own tasks (also as a chart by status), notifications and open issues assigned to
  them, including issues from projects they are not in.
- Archived projects are left out of every number.
- The browser sends its local date, so the overdue numbers match the labels on
  the tasks.

## API outline

An upload sends the file itself as the request body, with its name in the
address: `POST /projects/{id}/attachments?name=photo.png`.

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/auth/login` | Public | Sign in with saved email text and password |
| POST | `/auth/logout` | Public | Revoke current session and clear cookies |
| POST | `/auth/refresh` | Refresh cookie | Rotate session tokens |
| POST | `/auth/switch-user` | Public | Verify another saved email/password and replace the browser session |
| GET/PATCH | `/auth/me` | Signed in | Read or update own profile |
| POST | `/auth/change-password` | Signed in | Change own password and log out the user's other sessions |
| GET/POST/PATCH | `/employees[/{id}]` | Admin | List, create, edit, promote, and deactivate accounts |
| GET/POST/PATCH/DELETE | `/projects[/{id}]` | Admin writes; employee reads assigned projects | Project operations |
| GET | `/projects?archived=true` | Admin; employee sees assigned projects | List archived projects |
| POST | `/projects/{id}/archive`, `/projects/{id}/restore` | Admin | Archive or restore a project |
| GET/POST/PATCH/DELETE | `/projects/{id}/tasks`, `/tasks/{id}` | Admin writes; employee reads/updates own status | Task operations |
| POST | `/tasks/{id}/move` | Admin; employee moves own | Move a card to a column and place |
| GET | `/tasks/{id}/activity` | Admin or assigned employee | Task history |
| GET | `/tasks/calendar?from=YYYY-MM-DD&to=YYYY-MM-DD` | Signed in | Admin sees all; employee sees own |
| GET | `/projects/{id}/members` | Project members | Id and name of each member |
| GET/POST | `/projects/{id}/issues` | Project members | List or raise issues |
| GET | `/issues/{id}` | Project members and the assignee | Issue with its comments and history |
| PATCH | `/issues/{id}` | Admin; assignee for status only | Assign or change status |
| POST | `/issues/{id}/reopen` | Admin, reporter or assignee | Reopen a resolved or closed issue |
| POST | `/issues/{id}/comments` | Project members and the assignee | Add a comment, with optional @mentions |
| GET/POST | `/projects/{id}/attachments` | Project members | List or upload files; employees see project files and their own tasks' files |
| GET/POST | `/tasks/{id}/attachments` | Admin or assigned employee | List or upload files of a task |
| GET | `/attachments/{id}/download` | Same as the file's project or task | Download a file |
| DELETE | `/attachments/{id}` | Admin or uploader | Delete a file |
| GET | `/notifications[?before_id={id}]` | Signed in | List own notifications, 50 at a time |
| GET | `/notifications/unread-count` | Signed in | Count own unread notifications |
| POST | `/notifications/{id}/read`, `/notifications/read-all` | Signed in; own only | Mark one or all as read |
| POST | `/notifications/announcements` | Admin | Send a message to everyone or to chosen people |
| GET | `/dashboard[?today=YYYY-MM-DD]` | Signed in | Admin sees all active projects; employee sees own data |

Access cookies last 15 minutes. Refresh sessions last 8 hours unless Remember
me is selected, then they last 30 days. When the access cookie has expired, the
frontend refreshes the session automatically, including after a page reload. Logout revokes server sessions.

## Run tests

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest
```

Tests cover authentication, admin employee and project actions, employee scope checks, own task status changes, account switching, and logout revocation.

## Postman

Import the collection and environment files in `postman/`. The collection
creates a unique Admin account, logs in with its saved email text, and then
runs the admin API requests. Run it with Newman:

```powershell
npx --yes newman run postman\Project_Task_Management.postman_collection.json -e postman\Project_Task_Management.postman_environment.json
```

## Data model

```mermaid
erDiagram
    EMPLOYEES {
        INTEGER id PK
        TEXT email UK
        TEXT role
        BOOLEAN is_active
    }
    AUTH_SESSIONS {
        TEXT id PK
        INTEGER user_id FK
        TEXT refresh_token_hash
        DATETIME expires_at
        DATETIME revoked_at
    }
    PROJECTS {
        INTEGER id PK
        TEXT name
        TEXT description
        DATETIME archived_at
        INTEGER archived_by FK
    }
    TASKS {
        INTEGER id PK
        INTEGER project_id FK
        INTEGER assignee_id FK
        DATE due_date
        TEXT status
        TEXT priority
        INTEGER position
    }
    TASK_ACTIVITIES {
        INTEGER id PK
        INTEGER task_id FK
        TEXT action
        TEXT details
    }
    NOTIFICATIONS {
        INTEGER id PK
        INTEGER user_id FK
        TEXT message
        TEXT link
        DATETIME read_at
        DATETIME created_at
    }
    ISSUES {
        INTEGER id PK
        INTEGER project_id FK
        INTEGER task_id FK
        INTEGER reporter_id FK
        INTEGER assignee_id FK
        TEXT title
        TEXT description
        TEXT severity
        TEXT status
        DATETIME created_at
        DATETIME updated_at
    }
    ISSUE_COMMENTS {
        INTEGER id PK
        INTEGER issue_id FK
        INTEGER author_id FK
        TEXT body
        DATETIME created_at
    }
    ISSUE_ACTIVITIES {
        INTEGER id PK
        INTEGER issue_id FK
        INTEGER actor_id FK
        TEXT details
        DATETIME created_at
    }
    ATTACHMENTS {
        INTEGER id PK
        INTEGER project_id FK
        INTEGER task_id FK
        INTEGER uploader_id FK
        TEXT name
        TEXT content_type
        INTEGER size
        TEXT storage_key UK
        DATETIME created_at
    }
    PROJECTS ||--o{ ATTACHMENTS : has
    TASKS |o--o{ ATTACHMENTS : has
    EMPLOYEES ||--o{ ATTACHMENTS : uploads
    PROJECTS ||--o{ ISSUES : contains
    TASKS |o--o{ ISSUES : linked
    EMPLOYEES ||--o{ ISSUES : reports
    ISSUES ||--o{ ISSUE_COMMENTS : has
    ISSUES ||--o{ ISSUE_ACTIVITIES : records
    EMPLOYEES ||--o{ NOTIFICATIONS : receives
    EMPLOYEES ||--o{ AUTH_SESSIONS : owns
    EMPLOYEES ||--o{ TASKS : assigned
    EMPLOYEES |o--o{ PROJECTS : archived
    PROJECTS ||--o{ TASKS : contains
    TASKS ||--o{ TASK_ACTIVITIES : records
```

The API creates missing tables and applies additive compatibility updates to existing databases at startup.

## Project structure

```text
backend/app/
  models/       SQLAlchemy models
  routers/      Auth, employees, projects, tasks, dashboard APIs
  schemas/      Pydantic request and response validation
  storage.py    Saves and deletes attached files
  security.py   Password hashing, JWT cookies, session and RBAC dependencies
  services/     Database operations
frontend/src/
  api/          Cookie based API client
  context/      Authentication session state
  components/   Navigation, protected routes, profile menu, dialogs
  pages/        Admin, employee, login, profile, calendar pages
```

## GitHub and VS Code

Open this directory with **File → Open Folder** in VS Code. The repository is connected to `https://github.com/VamshikaGD/project-task-manager.git`. `.env`, local database files, uploaded files, virtual environments, and frontend build files are ignored by Git.
