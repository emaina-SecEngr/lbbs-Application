"""
Authentication Endpoint Tests
================================
Tests for: POST /api/v1/auth/register
           POST /api/v1/auth/login
           POST /api/v1/auth/refresh
           POST /api/v1/auth/verify
           POST /api/v1/auth/reset

Test IDs: AUTH-001 through AUTH-011
"""


# =============================================================
# AUTH-001: Successful Registration
# =============================================================
def test_register_success(client):
    """New user registration creates account with hashed password."""
    response = client.post("/api/v1/auth/register", json={
        "username": "newuser",
        "email": "newuser@test.com",
        "password": "SecurePass123!",
        "role": "volunteer",
        "full_name": "New User",
        "phone": "520-555-9999",
        "organization": "Test Org",
        "security_question_1": "What is your pet name?",
        "security_answer_1": "fluffy",
        "security_question_2": "What city were you born?",
        "security_answer_2": "tucson",
    })

    assert response.status_code == 201
    data = response.json()
    assert "success" in data["message"].lower() or "registered" in data["message"].lower()


# =============================================================
# AUTH-002: Duplicate Username Rejected
# =============================================================
def test_register_duplicate_username(client):
    """Duplicate username returns 409 Conflict."""
    # Register first user
    user_data = {
        "username": "duplicateuser",
        "email": "first@test.com",
        "password": "SecurePass123!",
        "role": "volunteer",
        "full_name": "First User",
        "phone": "520-555-0001",
        "organization": "Test Org",
        "security_question_1": "What is your pet name?",
        "security_answer_1": "fluffy",
        "security_question_2": "What city were you born?",
        "security_answer_2": "tucson",
    }
    client.post("/api/v1/auth/register", json=user_data)

    # Try same username with different email
    user_data["email"] = "second@test.com"
    response = client.post("/api/v1/auth/register", json=user_data)

    assert response.status_code == 409


# =============================================================
# AUTH-003: Duplicate Email Rejected
# =============================================================
def test_register_duplicate_email(client):
    """Duplicate email returns 409 Conflict."""
    user_data = {
        "username": "user_one",
        "email": "same@test.com",
        "password": "SecurePass123!",
        "role": "volunteer",
        "full_name": "User One",
        "phone": "520-555-0001",
        "organization": "Test Org",
        "security_question_1": "What is your pet name?",
        "security_answer_1": "fluffy",
        "security_question_2": "What city were you born?",
        "security_answer_2": "tucson",
    }
    client.post("/api/v1/auth/register", json=user_data)

    # Try different username with same email
    user_data["username"] = "user_two"
    response = client.post("/api/v1/auth/register", json=user_data)

    assert response.status_code == 409


# =============================================================
# AUTH-004: Successful Login
# =============================================================
def test_login_success(client, admin_user):
    """Valid credentials return access and refresh tokens."""
    response = client.post("/api/v1/auth/login", data={
        "username": "testadmin",
        "password": "AdminPass123!",
    })

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["username"] == "testadmin"
    assert data["user"]["role"] == "lbb_admin"


# =============================================================
# AUTH-005: Login with Wrong Password
# =============================================================
def test_login_invalid_password(client, admin_user):
    """Wrong password returns 401 Unauthorized."""
    response = client.post("/api/v1/auth/login", data={
        "username": "testadmin",
        "password": "WrongPassword!",
    })

    assert response.status_code == 401


# =============================================================
# AUTH-006: Login with Inactive Account
# =============================================================
def test_login_inactive_account(client, inactive_user):
    """Pending account returns 401 with approval message."""
    response = client.post("/api/v1/auth/login", data={
        "username": "pendinguser",
        "password": "PendingPass123!",
    })

    assert response.status_code == 401
    data = response.json()
    assert "pending" in data["detail"].lower() or "inactive" in data["detail"].lower()


# =============================================================
# AUTH-007: Token Refresh
# =============================================================
def test_token_refresh(client, admin_user):
    """Valid refresh token returns new access token."""
    # First login to get refresh token
    login_response = client.post("/api/v1/auth/login", data={
        "username": "testadmin",
        "password": "AdminPass123!",
    })
    refresh_token = login_response.json()["refresh_token"]

    # Use refresh token
    response = client.post("/api/v1/auth/refresh", json={
        "refresh_token": refresh_token,
    })

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


# =============================================================
# AUTH-008: Expired Token Rejected
# =============================================================
def test_expired_token_rejected(client):
    """Expired or invalid token returns 401."""
    response = client.get(
        "/api/v1/users",
        headers={"Authorization": "Bearer invalid.fake.token"}
    )

    assert response.status_code == 401


# =============================================================
# AUTH-009: Password Reset - Verify Security Questions
# =============================================================
def test_password_reset_verify(client, admin_user):
    """Correct security answers return reset token."""
    response = client.post("/api/v1/auth/verify", json={
        "username": "testadmin",
        "security_answer_1": "fluffy",
        "security_answer_2": "tucson",
    })

    assert response.status_code == 200
    data = response.json()
    assert "reset_token" in data


# =============================================================
# AUTH-010: Password Reset - Wrong Answers
# =============================================================
def test_password_reset_wrong_answers(client, admin_user):
    """Wrong security answers return 400 Bad Request."""
    response = client.post("/api/v1/auth/verify", json={
        "username": "testadmin",
        "security_answer_1": "wrong_answer",
        "security_answer_2": "wrong_answer",
    })

    assert response.status_code == 400


# =============================================================
# AUTH-011: Full Password Reset Flow
# =============================================================
def test_password_reset_complete(client, admin_user):
    """Reset token allows setting new password, user can login."""
    # Step 1: Verify security questions
    verify_response = client.post("/api/v1/auth/verify", json={
        "username": "testadmin",
        "security_answer_1": "fluffy",
        "security_answer_2": "tucson",
    })
    reset_token = verify_response.json()["reset_token"]

    # Step 2: Reset password
    reset_response = client.post("/api/v1/auth/reset", json={
        "reset_token": reset_token,
        "new_password": "BrandNewPass456!",
    })
    assert reset_response.status_code == 200

    # Step 3: Login with new password
    login_response = client.post("/api/v1/auth/login", data={
        "username": "testadmin",
        "password": "BrandNewPass456!",
    })
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()