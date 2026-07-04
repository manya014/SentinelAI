import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from core.config import settings
from core.database import engine, Base

# Import models so their tables are created
import incident_service.models  # noqa: F401
import knowledge_base_service.models  # noqa: F401
import investigation_engine.models  # noqa: F401

from incident_service.routes import router as incident_router
from knowledge_base_service.routes import router as knowledge_router
from ai_service.routes import router as ai_router
from retrieval_service.routes import router as retrieval_router
from investigation_engine.routes import router as investigation_router

# Setup Logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure directories exist
    os.makedirs(settings.DATA_DIR, exist_ok=True)
    os.makedirs(settings.SAMPLE_DATA_DIR, exist_ok=True)
    os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
    
    # Initialize DB
    logger.info("Initializing database...")
    Base.metadata.create_all(bind=engine)
    
    logger.info(f"Starting {settings.PROJECT_NAME} in {settings.ENVIRONMENT} mode...")
    yield
    logger.info("Shutting down...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(incident_router, prefix=settings.API_V1_STR)
app.include_router(knowledge_router, prefix=settings.API_V1_STR)
app.include_router(ai_router, prefix=settings.API_V1_STR)
app.include_router(retrieval_router, prefix=settings.API_V1_STR)
app.include_router(investigation_router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {"message": "Welcome to Sentinel AI API"}

@app.get("/health")
def health_check():
    return {
        "status": "ok", 
        "environment": settings.ENVIRONMENT, 
        "version": settings.VERSION,
        "docs_url": "/docs",
    }
