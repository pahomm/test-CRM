"""
Main FastAPI application for the Mini-CRM Lead Distribution System.
"""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import init_db
from app.routers import operators, sources, assignments, leads, requests


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for application startup and shutdown."""
    init_db()
    yield


# Create FastAPI application instance
app = FastAPI(
    title="Mini-CRM Lead Distribution System",
    description="Automatic lead distribution system with weighted operator assignment",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(operators.router)
app.include_router(sources.router)
app.include_router(assignments.router)
app.include_router(leads.router)
app.include_router(requests.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error", "error": str(exc)}
    )


@app.get("/", tags=["root"])
async def root():
    return {
        "message": "Mini-CRM Lead Distribution System API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "healthy", "service": "mini-crm-api"}
