"""
School Management Endpoint Tests
====================================
Tests for: POST   /api/v1/schools
           GET    /api/v1/schools
           GET    /api/v1/schools/{id}
           PATCH  /api/v1/schools/{id}
           DELETE /api/v1/schools/{id}
           POST   /api/v1/schools/{id}/principals
           DELETE /api/v1/schools/{id}/principals/{pid}
           POST   /api/v1/schools/{id}/photo-restrictions
           DELETE /api/v1/schools/{id}/photo-restrictions/{rid}

Test IDs: SCH-001 through SCH-009
"""


# =============================================================
# SCH-001: Create School
# =============================================================
def test_create_school(client, admin_user):
    """School created with all required fields."""
    user, token = admin_user

    response = client.post(
        "/api/v1/schools",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "school_name": "Tucson Magnet High",
            "school_district": "Tucson Unified",
            "school_address": "400 N 2nd Ave, Tucson AZ",
            "poc_name": "Maria Garcia",
            "poc_phone": "520-555-1111",
            "poc_email": "maria@tucsonusd.org",
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["school_name"] == "Tucson Magnet High"
    assert data["school_district"] == "Tucson Unified"


# =============================================================
# SCH-002: Duplicate School Name Rejected
# =============================================================
def test_create_school_duplicate_name(client, admin_user):
    """Duplicate school name returns 400."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    school_data = {
        "school_name": "Duplicate School",
        "school_district": "Tucson Unified",
        "school_address": "100 Main St",
        "poc_name": "John Doe",
        "poc_phone": "520-555-2222",
        "poc_email": "john@test.com",
    }

    # Create first — should work
    client.post("/api/v1/schools", headers=headers, json=school_data)

    # Create duplicate — should fail
    response = client.post("/api/v1/schools", headers=headers, json=school_data)

    assert response.status_code == 400


# =============================================================
# SCH-003: List Schools with District Filter
# =============================================================
def test_list_schools_filter_district(client, admin_user):
    """District filter returns correct subset."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    # Create schools in two districts
    client.post("/api/v1/schools", headers=headers, json={
        "school_name": "School A",
        "school_district": "Tucson Unified",
        "school_address": "111 A St",
        "poc_name": "A", "poc_phone": "520-555-0001", "poc_email": "a@test.com",
    })
    client.post("/api/v1/schools", headers=headers, json={
        "school_name": "School B",
        "school_district": "Sunnyside",
        "school_address": "222 B St",
        "poc_name": "B", "poc_phone": "520-555-0002", "poc_email": "b@test.com",
    })

    # Filter by Tucson Unified
    response = client.get(
        "/api/v1/schools?district=Tucson Unified",
        headers=headers
    )

    assert response.status_code == 200
    data = response.json()
    for school in data["schools"]:
        assert school["school_district"] == "Tucson Unified"


# =============================================================
# SCH-004: Partial Update School
# =============================================================
def test_update_school_partial(client, admin_user):
    """PATCH updates only sent fields."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    # Create school
    create_resp = client.post("/api/v1/schools", headers=headers, json={
        "school_name": "Update Test School",
        "school_district": "Tucson Unified",
        "school_address": "333 Old St",
        "poc_name": "Old Name",
        "poc_phone": "520-555-0000",
        "poc_email": "old@test.com",
    })
    school_id = create_resp.json()["id"]

    # Update ONLY the phone
    response = client.patch(
        f"/api/v1/schools/{school_id}",
        headers=headers,
        json={"poc_phone": "520-555-9999"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["poc_phone"] == "520-555-9999"
    # Other fields unchanged
    assert data["poc_name"] == "Old Name"
    assert data["school_address"] == "333 Old St"


# =============================================================
# SCH-005: Delete School with CASCADE
# =============================================================
def test_delete_school_cascade(client, admin_user):
    """Delete removes school and associated principals."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    # Create school
    create_resp = client.post("/api/v1/schools", headers=headers, json={
        "school_name": "Delete Test School",
        "school_district": "Tucson Unified",
        "school_address": "444 Gone St",
        "poc_name": "Bye", "poc_phone": "520-555-0000", "poc_email": "bye@test.com",
    })
    school_id = create_resp.json()["id"]

    # Add a principal
    client.post(
        f"/api/v1/schools/{school_id}/principals",
        headers=headers,
        json={"name": "Principal Smith", "title": "Head Principal"}
    )

    # Delete school
    response = client.delete(
        f"/api/v1/schools/{school_id}",
        headers=headers
    )
    assert response.status_code == 200

    # Verify school is gone
    get_resp = client.get(
        f"/api/v1/schools/{school_id}",
        headers=headers
    )
    assert get_resp.status_code == 404


# =============================================================
# SCH-006: Add Principal to School
# =============================================================
def test_add_principal(client, admin_user):
    """Principal added to school."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    # Create school
    create_resp = client.post("/api/v1/schools", headers=headers, json={
        "school_name": "Principal Test School",
        "school_district": "Tucson Unified",
        "school_address": "555 Lead St",
        "poc_name": "Test", "poc_phone": "520-555-0000", "poc_email": "test@test.com",
    })
    school_id = create_resp.json()["id"]

    # Add principal
    response = client.post(
        f"/api/v1/schools/{school_id}/principals",
        headers=headers,
        json={"name": "Dr. Johnson", "title": "Principal"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Dr. Johnson"


# =============================================================
# SCH-007: Remove Principal
# =============================================================
def test_remove_principal(client, admin_user):
    """Principal removed from school."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    # Create school
    create_resp = client.post("/api/v1/schools", headers=headers, json={
        "school_name": "Remove Principal School",
        "school_district": "Tucson Unified",
        "school_address": "666 Remove St",
        "poc_name": "Test", "poc_phone": "520-555-0000", "poc_email": "rm@test.com",
    })
    school_id = create_resp.json()["id"]

    # Add principal
    add_resp = client.post(
        f"/api/v1/schools/{school_id}/principals",
        headers=headers,
        json={"name": "Leaving Principal"}
    )
    principal_id = add_resp.json()["id"]

    # Remove principal
    response = client.delete(
        f"/api/v1/schools/{school_id}/principals/{principal_id}",
        headers=headers
    )

    assert response.status_code == 200


# =============================================================
# SCH-008: Add Photo Restriction
# =============================================================
def test_add_photo_restriction(client, admin_user):
    """Student added to no-photo list."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    # Create school
    create_resp = client.post("/api/v1/schools", headers=headers, json={
        "school_name": "Photo Test School",
        "school_district": "Tucson Unified",
        "school_address": "777 Photo St",
        "poc_name": "Test", "poc_phone": "520-555-0000", "poc_email": "photo@test.com",
    })
    school_id = create_resp.json()["id"]

    # Add photo restriction
    response = client.post(
        f"/api/v1/schools/{school_id}/photo-restrictions",
        headers=headers,
        json={
            "student_name": "Jane Student",
            "class_assignment": "8th Grade - Room 101",
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["student_name"] == "Jane Student"


# =============================================================
# SCH-009: Remove Photo Restriction
# =============================================================
def test_remove_photo_restriction(client, admin_user):
    """Student removed from no-photo list."""
    user, token = admin_user
    headers = {"Authorization": f"Bearer {token}"}

    # Create school
    create_resp = client.post("/api/v1/schools", headers=headers, json={
        "school_name": "Remove Photo School",
        "school_district": "Tucson Unified",
        "school_address": "888 Remove St",
        "poc_name": "Test", "poc_phone": "520-555-0000", "poc_email": "rp@test.com",
    })
    school_id = create_resp.json()["id"]

    # Add photo restriction
    add_resp = client.post(
        f"/api/v1/schools/{school_id}/photo-restrictions",
        headers=headers,
        json={"student_name": "Remove Student"}
    )
    restriction_id = add_resp.json()["id"]

    # Remove restriction
    response = client.delete(
        f"/api/v1/schools/{school_id}/photo-restrictions/{restriction_id}",
        headers=headers
    )

    assert response.status_code == 200