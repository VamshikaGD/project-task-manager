from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from app.database import Base, engine, upgrade_schema
from app.models import Employee as Employee
from app.models import Project as Project
from app.models import Task as Task
from app.routers import attachments, auth, dashboard, employees, issues, notifications, projects, tasks


Base.metadata.create_all(bind=engine)
upgrade_schema()

app = FastAPI(title="Project & Task Management API")
cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in cors_origins if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(notifications.router)
app.include_router(issues.router)
app.include_router(attachments.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
