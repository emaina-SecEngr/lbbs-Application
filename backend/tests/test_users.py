"""
User Management Endpoint Tests
=================================
Tests for: GET    /api/v1/users
           GET    /api/v1/users/{id}
           PATCH  /api/v1/users/{id}
           DELETE /api/v1/users/{id}

Test IDs: USER-001 through USER-005
"""


# =============================================================
# USER-001: Admin Can List Users
# =============================================================
def test_list_users_admin(client, admin_user):
    """Admin can list all users with pagination."""
    user, token = admin_user

    response = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "users" in data
    assert "total" in data
    assert data["total"] >= 1


# =============================================================
# USER-002: Volunteer Cannot List Users
# =============================================================
def test_list_users_unauthorized(client, volunteer_user):
    """Volunteer gets 403 Forbidden on admin endpoint."""
    user, token = volunteer_user

    response = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


# =============================================================
# USER-003: Get User by ID
# =============================================================
def test_get_user_by_id(client, admin_user):
    """Valid ID returns user details without password hash."""
    user, token = admin_user

    response = client.get(
        f"/api/v1/users/{user.id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testadmin"
    assert data["email"] == "admin@test.com"
    # Security check: password hash must NEVER appear in response
    assert "password_hash" not in data
    assert "security_answer_1_hash" not in data
    assert "security_answer_2_hash" not in data


# =============================================================
# USER-004: Admin Activates User Account
# =============================================================
def test_update_user_activate(client, admin_user, inactive_user):
    """Admin can set is_active=True to approve pending registration."""
    admin, token = admin_user

    response = client.patch(
        f"/api/v1/users/{inactive_user.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": True}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is True

    # Verify activated user can now login
    login_response = client.post("/api/v1/auth/login", data={
        "username": "pendinguser",
        "password": "PendingPass123!",
    })
    assert login_response.status_code == 200


# =============================================================
# USER-005: Deactivate User (Soft Delete)
# =============================================================
def test_deactivate_user(client, admin_user, volunteer_user):
    """Admin soft-deletes user by setting is_active=False."""
    admin, admin_token = admin_user
    volunteer, vol_token = volunteer_user

    response = client.delete(
        f"/api/v1/users/{volunteer.id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200

    # Verify deactivated user cannot login
    login_response = client.post("/api/v1/auth/login", data={
        "username": "testvolunteer",
        "password": "VolunteerPass123!",
    })
    assert login_response.status_code == 401


# =============================================================
# USER-006: Get Non-Existent User Returns 404
# =============================================================
def test_get_user_not_found(client, admin_user):
    """Invalid user ID returns 404."""
    user, token = admin_user

    response = client.get(
        "/api/v1/users/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404


# =============================================================
# SEC-006: Non-Admin Cannot Access Admin Endpoints
# =============================================================
def test_school_admin_cannot_list_users(client, school_admin_user):
    """School admin gets 403 on user management endpoints."""
    user, token = school_admin_user

    response = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


# =============================================================
# SEC-009: No Token Returns 401
# =============================================================
def test_no_token_rejected(client):
    """Request without authorization header returns 401."""
    response = client.get("/api/v1/users")

    assert response.status_code == 401