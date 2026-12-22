from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.agent import router as agent_router
from app.api.auth import router as auth_router
from app.config import APP_NAME
from app.database.connection import check_database_connection
from app.llm.ollama_client import ollama_client

app = FastAPI(
    title=APP_NAME,
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent_router)
app.include_router(auth_router)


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

