"""
LBBS Application Entry Point
===============================
To run:
    uvicorn main:app --reload --port 8000
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine, SessionLocal

# Import all models so SQLAlchemy discovers them and creates tables
from app.models.user import User  # noqa: F401
from app.core.security import hash_password
from app.models.school import School, SchoolPrincipal, PhotoRestriction  # noqa: F401
from app.models.event import (  # noqa: F401
    AcademicYear, LBBEvent, EventRegistration, VolunteerEventSignup,
)
from app.models.life_skills_class import VolunteerProfile, LifeSkillsClass  # noqa: F401
from app.models.survey import VolunteerSurvey, StudentSurvey, SchoolSurvey  # noqa: F401
from app.models.donation import Donation  # noqa: F401

# Import route handlers
from app.routes.auth import router as auth_router
from app.routes.users import router as users_router
from app.routes.events import router as events_router
from app.routes.schools import router as schools_router
from app.routes.volunteers import router as volunteers_router
from app.routes.donations import router as donations_router
from app.routes.surveys import router as surveys_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting Life Beyond the Books Scheduler...")
    logger.info(f"📊 Environment: {settings.APP_ENV}")
    logger.info(f"🗄️  Database: {settings.DATABASE_URL[:50]}...")

    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created/verified")
    
    # Auto-seed default admin
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            logger.info("Admin user not found, creating default admin...")
            new_admin = User(
                username="admin",
                email="admin@example.com",
                password_hash=hash_password("admin123"),
                first_name="Admin",
                last_name="User",
                phone_number="555-0199",
                role="School Administrator",
                is_active=True,
                security_question_1="Default setup?",
                security_answer_1=hash_password("yes"),
                security_question_2="What is default?",
                security_answer_2=hash_password("admin"),
                affiliation="System",
            )
            db.add(new_admin)
            db.commit()
            logger.info("✅ Successfully created default admin user (admin/admin123)")
    except Exception as e:
        logger.error(f"Failed to seed default admin: {e}")
        db.rollback()
    finally:
        db.close()

    logger.info(f"📖 API docs available at: http://localhost:{settings.PORT}/docs")

    yield

    logger.info("👋 Shutting down LBBS...")


app = FastAPI(
    title=settings.APP_NAME,
    description="Scheduling application for Life Beyond the Books, "
                "a Tucson-based non-profit that pairs community professionals "
                "with 8th grade students for experiential life skills classes.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Route Handlers
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(events_router, prefix="/api/v1")
app.include_router(schools_router, prefix="/api/v1")
app.include_router(volunteers_router, prefix="/api/v1")
app.include_router(donations_router, prefix="/api/v1")
app.include_router(surveys_router, prefix="/api/v1")


@app.get("/", tags=["Status"])
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Status"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }
