
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api import faculty_batches, faculty_materials
from app.api.admin_batches import (
    router as admin_batches_router,
)
from app.api.admin_course_faculty import (
    router as admin_course_faculty_router,
)
from app.api.admin_course_materials import router as admin_course_materials_router
from app.api.admin_courses import router as admin_courses_router
from app.api.admin_exam_updates import router as admin_exam_updates_router
from app.api.admin_faculty import router as admin_faculty_router
from app.api.admin_faculty_profiles import (
    router as admin_faculty_profiles_router,
)
from app.api.agent import router as agent_router
from app.api.auth import router as auth_router
from app.api.faculty_auth import router as faculty_auth_router
from app.api.faculty_courses import (
    router as faculty_courses_router,
)
from app.api.faculty_profile import router as faculty_profile_router
from app.api.reviewer_auth import router as reviewer_auth_router
from app.api.student_auth import router as student_auth_router
from app.api.student_courses import router as student_courses_router
from app.api.student_exam_updates import router as student_exam_updates_router
from app.config import APP_NAME
from app.database.connection import check_database_connection
from app.llm.ollama_client import ollama_client

app = FastAPI(
    title=APP_NAME,
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        # Local Next.js dashboard / Electron development
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3210",
        "http://127.0.0.1:3210",
        # Expo / mobile development
        "http://localhost:8081",
        "http://127.0.0.1:8081",
        "http://10.67.144.10:8081",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent_router)
app.include_router(auth_router)
app.include_router(admin_courses_router)
app.include_router(student_auth_router)
app.include_router(student_courses_router)
app.include_router(student_exam_updates_router)
app.include_router(admin_exam_updates_router)
app.include_router(faculty_auth_router)
app.include_router(admin_faculty_router)
app.include_router(faculty_profile_router)
app.include_router(reviewer_auth_router)
app.include_router(admin_faculty_profiles_router)
app.include_router(admin_course_faculty_router)
app.include_router(faculty_batches.router)
app.include_router(faculty_courses_router)
app.include_router(faculty_materials.router)
app.include_router(admin_batches_router)
app.include_router(admin_course_materials_router)


@app.get("/")
async def root():
    return {
        "application": APP_NAME,
        "status": "running",
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "backend",
    }


@app.get("/health/ollama")
async def ollama_health():
    try:
        result = await ollama_client.check_connection()

        models = [
            item["name"]
            for item in result.get("models", [])
        ]

        return {
            "status": "connected",
            "configured_model": ollama_client.model,
            "installed_models": models,
        }

    except SQLAlchemyError as error:
        return {
            "status": "disconnected",
            "error": str(error),
        }


@app.get("/health/database")
async def database_health():
    try:
        check_database_connection()

        return {
            "status": "connected",
            "database": "school_management",
        }

    except SQLAlchemyError as error:
        return {
            "status": "disconnected",
            "error": str(error),
        }