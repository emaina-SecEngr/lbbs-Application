"""
Test Configuration & Shared Fixtures
======================================
This file is automatically loaded by pytest.
It provides:
  - In-memory SQLite database for test isolation
  - FastAPI TestClient for API endpoint testing
  - Pre-authenticated user fixtures (admin, volunteer, school_admin)
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.core.security import hash_password, create_access_token
from app.models.user import User
from main import app

import uuid

# ── In-Memory Test Database ──
# Each test gets a completely fresh database
SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture(scope="function")
def db_session():
    """
    Creates all tables before each test,
    drops them after. Complete isolation.
    """
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """
    FastAPI TestClient that uses the test database
    instead of the real database.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ── Pre-Built User Fixtures ──

@pytest.fixture
def admin_user(db_session):
    """Create an active admin user and return (user, token)."""
    user = User(
        id=str(uuid.uuid4()),
        username="testadmin",
        email="admin@test.com",
        password_hash=hash_password("AdminPass123!"),
        role="lbb_admin",
        is_active=True,
        full_name="Test Admin",
        phone="520-555-0001",
        organization="LBB Test",
        security_question_1="What is your pet name?",
        security_answer_1_hash=hash_password("fluffy"),
        security_question_2="What city were you born?",
        security_answer_2_hash=hash_password("tucson"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token({"sub": user.id, "role": user.role})
    return user, token


@pytest.fixture
def volunteer_user(db_session):
    """Create an active volunteer user and return (user, token)."""
    user = User(
        id=str(uuid.uuid4()),
        username="testvolunteer",
        email="volunteer@test.com",
        password_hash=hash_password("VolunteerPass123!"),
        role="volunteer",
        is_active=True,
        full_name="Test Volunteer",
        phone="520-555-0002",
        organization="Volunteer Org",
        security_question_1="What is your pet name?",
        security_answer_1_hash=hash_password("buddy"),
        security_question_2="What city were you born?",
        security_answer_2_hash=hash_password("phoenix"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token({"sub": user.id, "role": user.role})
    return user, token


@pytest.fixture
def school_admin_user(db_session):
    """Create an active school admin user and return (user, token)."""
    user = User(
        id=str(uuid.uuid4()),
        username="testschooladmin",
        email="schooladmin@test.com",
        password_hash=hash_password("SchoolPass123!"),
        role="school_admin",
        is_active=True,
        full_name="Test School Admin",
        phone="520-555-0003",
        organization="Test School District",
        security_question_1="What is your pet name?",
        security_answer_1_hash=hash_password("rex"),
        security_question_2="What city were you born?",
        security_answer_2_hash=hash_password("flagstaff"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token({"sub": user.id, "role": user.role})
    return user, token


@pytest.fixture
def inactive_user(db_session):
    """Create an inactive user (pending approval)."""
    user = User(
        id=str(uuid.uuid4()),
        username="pendinguser",
        email="pending@test.com",
        password_hash=hash_password("PendingPass123!"),
        role="volunteer",
        is_active=False,
        full_name="Pending User",
        phone="520-555-0004",
        organization="Pending Org",
        security_question_1="What is your pet name?",
        security_answer_1_hash=hash_password("spot"),
        security_question_2="What city were you born?",
        security_answer_2_hash=hash_password("mesa"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user