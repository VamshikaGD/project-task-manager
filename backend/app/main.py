from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine, upgrade_sqlite_schema
from app.models import Employee as Employee
from app.models import Project as Project
from app.models import Task as Task
from app.routers import dashboard, employees, projects, tasks


Base.metadata.create_all(bind=engine)
upgrade_sqlite_schema()

app = FastAPI(title="Project & Task Management API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(employees.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
