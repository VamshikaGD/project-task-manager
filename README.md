# Project & Task Management

A small full-stack application for organizing projects, assigning tasks to
employees, filtering work, and viewing dashboard totals.

## Tech stack

- Backend: Python, FastAPI, SQLAlchemy, Pydantic
- Database: SQLite
- Frontend: React, Vite, plain CSS, browser `fetch`
- API testing: Postman and Newman
- Version control: Git and GitHub

## Features

- Create, list, view, update, and delete projects
- Create tasks inside projects and assign them to employees
- Update task details, assignee, priority, and status
- Delete tasks with a confirmation prompt
- Drag tasks between Todo, In Progress, and Completed on a Kanban board
- Search projects and switch between task list and board views
- Set task due dates and view deadlines in day, week, or month calendar modes
- Review a task activity timeline for creation, assignment, status, and detail changes
- Compare employee open, completed, and overdue task counts with workload indicators
- Filter tasks by status or assignee
- Search task titles and descriptions
- Sort tasks by creation date or priority rank
- View project and task totals, status counts, and employee distribution
- Loading, error, empty, and validation states in the UI

## Project structure

```text
pd_task1/
|-- backend/
|   |-- app/
|   |   |-- main.py              # FastAPI app and CORS setup
|   |   |-- database.py          # SQLite engine and session
|   |   |-- models/              # SQLAlchemy tables
|   |   |-- schemas/             # Pydantic request/response models
|   |   |-- routers/             # HTTP routes
|   |   |-- services/            # Business logic and database queries
|   |   `-- seed.py              # Seed employee script
|   `-- requirements.txt
|-- frontend/
|   |-- src/
|   |   |-- api/                 # Fetch API client
|   |   |-- components/          # Reusable UI components
|   |   |-- pages/               # Projects, details, dashboard
|   |   |-- App.jsx              # Hash navigation
|   |   `-- styles.css
|   |-- package.json
|   `-- vite.config.js
|-- postman/
|   |-- Project_Task_Management.postman_collection.json
|   `-- Project_Task_Management.postman_environment.json
`-- README.md
```

## Setup

### Requirements

- Python 3.13 or newer
- Node.js 20 or newer
- npm

### Backend

```powershell
cd backend
py -3.13 -m pip install -r requirements.txt
py -3.13 -m app.seed
py -3.13 -m uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`.
Interactive documentation is available at `http://127.0.0.1:8000/docs`.

The SQLite database is created as `backend/task_management.db`. The database
file is ignored by Git.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

The backend allows the Vite development origins at both
`http://localhost:5173` and `http://127.0.0.1:5173`.

### Production frontend build

```powershell
cd frontend
npm run build
```

The static build is written to `frontend/dist`.

## Database design

```mermaid
erDiagram
    EMPLOYEES {
        INTEGER id PK
        TEXT name
        TEXT email UK
    }

    PROJECTS {
        INTEGER id PK
        TEXT name
        TEXT description
        DATETIME created_at
    }

    TASKS {
        INTEGER id PK
        INTEGER project_id FK
        INTEGER assignee_id FK
        TEXT title
        TEXT description
        TEXT status
        TEXT priority
        DATE due_date
        DATETIME created_at
        DATETIME updated_at
    }
    TASK_ACTIVITIES {
        INTEGER id PK
        INTEGER task_id FK
        TEXT action
        TEXT details
        DATETIME created_at
    }

    PROJECTS ||--o{ TASKS : contains
    EMPLOYEES ||--o{ TASKS : assigned
    TASKS ||--o{ TASK_ACTIVITIES : records
```

### Relationships and constraints

- A project has many tasks.
- An employee can have many tasks.
- A task belongs to one project.
- A task may have no assignee.
- Deleting a project deletes its tasks through `ON DELETE CASCADE`.
- Employee deletion is intentionally out of scope.
- SQLite foreign keys are enabled with `PRAGMA foreign_keys=ON`.
- Status values are `Todo`, `In Progress`, and `Completed`.
- Priority values are `Low`, `Medium`, and `High`.
- Database check constraints and Pydantic validation enforce status and priority.
- Timestamps are created in UTC and returned with a `Z` suffix.

## API details

All JSON request bodies use `Content-Type: application/json`.

| Method | Endpoint | Description | Success |
| --- | --- | --- | --- |
| GET | `/health` | Health check | 200 |
| GET | `/projects` | List projects | 200 |
| POST | `/projects` | Create project | 201 |
| GET | `/projects/{id}` | Project details and tasks | 200 |
| PATCH | `/projects/{id}` | Update project | 200 |
| DELETE | `/projects/{id}` | Delete project and tasks | 204 |
| GET | `/employees` | List employees | 200 |
| POST | `/employees` | Add employee | 201 |
| POST | `/projects/{id}/tasks` | Create task | 201 |
| GET | `/projects/{id}/tasks` | List/filter/search/sort tasks | 200 |
| GET | `/tasks/{id}` | Get task | 200 |
| PATCH | `/tasks/{id}` | Update task details/status | 200 |
| DELETE | `/tasks/{id}` | Delete a task | 204 |
| GET | `/dashboard` | Dashboard summary | 200 |
| GET | `/tasks/calendar?from=YYYY-MM-DD&to=YYYY-MM-DD` | Tasks with due dates in a range | 200 |
| GET | `/tasks/{id}/activity` | Task activity timeline | 200 |

### Task query parameters

`GET /projects/{id}/tasks` accepts:

- `status=Todo|In Progress|Completed`
- `assignee_id=<employee id>`
- `search=<text>`
- `sort_by=created_at|priority|due_date`
- `sort_order=asc|desc`

Examples:

```text
GET /projects/1/tasks?status=Todo&assignee_id=2
GET /projects/1/tasks?search=website&sort_by=priority&sort_order=desc
```

Priority sorting uses rank order: High, Medium, Low.

### Request examples

Create a project:

```json
{
  "name": "Website Redesign",
  "description": "Refresh the public website"
}
```

Create a task:

```json
{
  "title": "Prepare wireframes",
  "description": "Create desktop and mobile layouts",
  "assignee_id": 1,
  "status": "Todo",
  "priority": "High"
}
```

### Status codes

- `200` - Successful read/update
- `201` - Resource created
- `204` - Resource deleted
- `404` - Project, employee, or task not found
- `409` - Duplicate employee email
- `422` - Invalid request data

## Postman testing

Import both files in `postman/` into Postman and select the local environment.
The collection creates a unique employee email for safe reruns.

Run from the command line with Newman:

```powershell
npx --yes newman run postman\Project_Task_Management.postman_collection.json -e postman\Project_Task_Management.postman_environment.json
```

The collection contains success flows and edge cases for validation,
unknown IDs, duplicate employees, filtering, search, sorting, and deletion.

## Design decisions

- **FastAPI** provides simple typed APIs and generated OpenAPI documentation.
- **SQLAlchemy** keeps table relationships and foreign keys explicit.
- **SQLite** requires no separate database server, which is suitable for this
  junior assessment and local development.
- **Pydantic** validates input before it reaches business logic.
- **Routers/services split** keeps HTTP concerns separate from database logic.
- **Simple functions** are used instead of classes because the application does
  not need class state or complex inheritance.
- **React with plain CSS** keeps the frontend easy to explain and modify.
- **Hash navigation** avoids a routing dependency while supporting project
  details and dashboard URLs.
- **One task PATCH endpoint** handles details, assignee, status, and priority.
- **UTC timestamps** make the stored time convention unambiguous.
- **Database constraints plus Pydantic validation** provide both API and
  database-level protection.

## GitHub and VS Code workflow

This workspace is connected to `https://github.com/VamshikaGD/project-task-manager.git`.
Open the folder in VS Code with **File → Open Folder**, then use the integrated
terminal for the backend and frontend commands above. To publish later changes:

```powershell
git add README.md backend frontend postman .gitignore
git commit -m "Improve TaskFlow workspace and task board"
git push origin main
```

The SQLite database, virtual environment, `node_modules`, and build output are
ignored so local machine files are not uploaded to GitHub.

## Current scope

This version provides project and task management, employee assignment, a
database-backed dashboard, project and task search/filtering, a draggable task
board, employee workload indicators, due date calendar, and task activity
history. Authentication, role-based access, full employee administration,
notifications, comments, attachments, time tracking, and reports are not yet
implemented. The API is intended for local development and does not yet enforce
user authentication.

Existing SQLite databases are upgraded additively at startup to add task due
dates and the task activity table. Existing tasks remain available and begin
with no due date.
