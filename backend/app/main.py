"""
FastAPI Application Entry Point for Intelligent Botnet Detection System.
"""

import sys
from pathlib import Path
from contextlib import asynccontextmanager

# Ensure backend root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import router as api_router
from app.config import settings
from app.database.connection import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize database schema
    print(f"[*] Initializing SQLite Database at {settings.DATABASE_URL}...")
    init_db()
    print("[+] Database tables initialized.")
    yield
    # Shutdown
    print("[*] Shutting down Botnet Detection API.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Intelligent Botnet Traffic Detection and Classification using Lightweight, Explainable and Uncertainty-Aware ML",
    lifespan=lifespan,
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all during development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Attach API endpoints
app.include_router(api_router, prefix=settings.API_V1_PREFIX)

# Serve built React frontend if available
frontend_dist = settings.BASE_DIR / "frontend" / "dist"
if frontend_dist.exists():
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse

    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_react_app(full_path: str):
        file_path = frontend_dist / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(frontend_dist / "index.html")
else:
    @app.get("/")
    def root():
        return {
            "message": f"{settings.PROJECT_NAME} API is online",
            "version": settings.VERSION,
            "docs_url": "/docs",
            "api_prefix": settings.API_V1_PREFIX,
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
