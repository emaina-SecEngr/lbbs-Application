"""
SCIM 2.0 Provisioning Endpoints
====================================
System for Cross-domain Identity Management (SCIM)
allows Identity Providers (Okta, Entra ID, SailPoint)
to automatically manage users in our application.

HOW IT WORKS:
  1. HR system adds employee → IdP creates account
  2. IdP calls POST /scim/v2/Users → LBBS creates user
  3. Employee changes role → IdP calls PATCH → LBBS updates
  4. Employee leaves → IdP calls PATCH (active=false) → LBBS deactivates

ENDPOINTS:
  GET    /scim/v2/Users            → List users (with filter)
  GET    /scim/v2/Users/{id}       → Get single user
  POST   /scim/v2/Users            → Create user (provision)
  PATCH  /scim/v2/Users/{id}       → Update user (modify/deactivate)
  DELETE /scim/v2/Users/{id}       → Deactivate user (deprovision)
  GET    /scim/v2/ServiceProviderConfig → SCIM capabilities

SCIM SPEC: RFC 7644 (https://tools.ietf.org/html/rfc7644)

WHY SCIM MATTERS FOR 1000 SCHOOLS:
  Without SCIM: Admin manually creates 2,500 accounts → weeks of work
  With SCIM:    Okta pushes 2,500 accounts automatically → minutes
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import hash_password
from app.models.user import User
import uuid
from datetime import datetime

router = APIRouter(prefix="/scim/v2", tags=["SCIM Provisioning"])


# ── Helper: Map IdP groups to LBBS roles ──
# When Okta/Entra sends a user, they include group memberships.
# We map those groups to our application roles.
GROUP_TO_ROLE = {
    "LBBS-Admins": "lbb_admin",
    "LBBS-IT-Support": "it_support",
    "LBBS-School-Admins": "school_admin",
    "LBBS-Volunteers": "volunteer",
    # District-specific groups
    "Tucson-USD-Admins": "school_admin",
    "Sunnyside-USD-Admins": "school_admin",
    "Amphitheater-USD-Admins": "school_admin",
}

# Default role if no matching group is found
DEFAULT_ROLE = "volunteer"


def map_groups_to_role(groups: list) -> str:
    """
    Maps IdP group memberships to a single LBBS role.
    Priority: lbb_admin > it_support > school_admin > volunteer

    Example:
      groups = ["LBBS-School-Admins", "All-Staff"]
      → returns "school_admin"
    """
    role_priority = ["lbb_admin", "it_support", "school_admin", "volunteer"]

    for priority_role in role_priority:
        for group in groups:
            if GROUP_TO_ROLE.get(group) == priority_role:
                return priority_role

    return DEFAULT_ROLE


def user_to_scim_response(user: User) -> dict:
    """
    Converts our User model to SCIM 2.0 response format.
    SCIM has a specific JSON structure that IdPs expect.

    Our User model:                    SCIM format:
    ──────────────                     ────────────
    user.id                        →   id
    user.username                  →   userName
    user.first_name + last_name    →   name.givenName + familyName
    user.email                     →   emails[0].value
    user.phone_number              →   phoneNumbers[0].value
    user.is_active                 →   active
    user.role                      →   groups[0].display
    """
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
        "id": str(user.id),
        "userName": user.username,
        "name": {
            "givenName": user.first_name or "",
            "familyName": user.last_name or "",
            "formatted": f"{user.first_name or ''} {user.last_name or ''}".strip(),
        },
        "emails": [
            {
                "value": user.email,
                "type": "work",
                "primary": True,
            }
        ],
        "phoneNumbers": [
            {
                "value": user.phone_number or "",
                "type": "work",
            }
        ] if user.phone_number else [],
        "active": user.is_active,
        "groups": [
            {
                "value": user.role,
                "display": user.role.replace("_", " ").title(),
            }
        ],
        "meta": {
            "resourceType": "User",
            "created": user.created_at.isoformat() if user.created_at else None,
            "lastModified": user.updated_at.isoformat() if user.updated_at else None,
            "location": f"/scim/v2/Users/{user.id}",
        },
    }


# =============================================================
# GET /scim/v2/ServiceProviderConfig
# =============================================================
@router.get("/ServiceProviderConfig")
async def get_service_provider_config():
    """
    Returns SCIM capabilities of our application.
    IdPs call this first to understand what we support.
    This is like a menu — "here's what we can do."
    """
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
        "documentationUri": "https://lbbs.lifebeyondthebooksaz.org/docs",
        "patch": {"supported": True},
        "bulk": {"supported": False, "maxOperations": 0, "maxPayloadSize": 0},
        "filter": {"supported": True, "maxResults": 200},
        "changePassword": {"supported": False},
        "sort": {"supported": False},
        "etag": {"supported": False},
        "authenticationSchemes": [
            {
                "type": "oauthbearertoken",
                "name": "OAuth Bearer Token",
                "description": "Authentication using OAuth2 Bearer Token",
            }
        ],
    }


# =============================================================
# GET /scim/v2/Users — List Users (with filter support)
# =============================================================
@router.get("/Users")
async def scim_list_users(
    filter: str = Query(None, description="SCIM filter (e.g., userName eq \"john\")"),
    startIndex: int = Query(1, description="1-based start index"),
    count: int = Query(100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """
    List users in SCIM format.
    IdPs use this to sync their user list with ours.

    Supports basic SCIM filtering:
      ?filter=userName eq "john"
      ?filter=email eq "john@school.org"

    WHY FILTERING MATTERS:
      Okta: "Does john@school.org already have an account?"
      → GET /scim/v2/Users?filter=email eq "john@school.org"
      → If found: update existing
      → If not found: create new
    """
    query = db.query(User)

    # Parse basic SCIM filter
    if filter:
        if 'userName eq' in filter:
            value = filter.split('"')[1]
            query = query.filter(User.username == value)
        elif 'email eq' in filter or 'emails.value eq' in filter:
            value = filter.split('"')[1]
            query = query.filter(User.email == value)

    total = query.count()
    users = query.offset(startIndex - 1).limit(count).all()

    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": total,
        "startIndex": startIndex,
        "itemsPerPage": count,
        "Resources": [user_to_scim_response(u) for u in users],
    }


# =============================================================
# GET /scim/v2/Users/{id} — Get Single User
# =============================================================
@router.get("/Users/{user_id}")
async def scim_get_user(
    user_id: str,
    db: Session = Depends(get_db),
):
    """
    Returns a single user in SCIM format.
    IdPs call this to verify a user's current state.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={
            "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
            "detail": "User not found",
            "status": "404",
        })

    return user_to_scim_response(user)


# =============================================================
# POST /scim/v2/Users — Create User (Provision)
# =============================================================
@router.post("/Users", status_code=201)
async def scim_create_user(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Creates a new user from IdP provisioning request.

    THIS IS THE KEY ENDPOINT FOR AUTOMATED PROVISIONING.

    When Okta/Entra decides a user needs LBBS access:
      1. HR adds employee to Active Directory
      2. Okta syncs with AD, sees new employee
      3. Okta group rules assign "LBBS-School-Admins" group
      4. Okta SCIM connector calls THIS endpoint
      5. User is created and can login immediately via SSO

    For 1000 schools:
      District adds 2000 school admins to AD
      → Okta syncs and calls this endpoint 2000 times
      → All accounts created in minutes
      → Zero manual work
    """
    scim_data = await request.json()

    # Extract user data from SCIM format
    username = scim_data.get("userName", "")
    emails = scim_data.get("emails", [])
    email = emails[0]["value"] if emails else ""
    name = scim_data.get("name", {})
    first_name = name.get("givenName", "")
    last_name = name.get("familyName", "")
    phone_numbers = scim_data.get("phoneNumbers", [])
    phone = phone_numbers[0]["value"] if phone_numbers else ""

    # Map IdP groups to LBBS role
    groups = [g.get("display", g.get("value", "")) for g in scim_data.get("groups", [])]
    role = map_groups_to_role(groups)

    # Extract custom attributes (affiliation, school)
    enterprise_ext = scim_data.get("urn:ietf:params:scim:schemas:extension:enterprise:2.0:User", {})
    affiliation = enterprise_ext.get("organization", "")

    # Check for duplicate
    existing = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail={
            "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
            "detail": f"User with username '{username}' or email '{email}' already exists",
            "status": "409",
        })

    # Create user
    # NOTE: No password needed — SSO handles authentication
    # We set a random hash so the password_hash column isn't empty
    user = User(
        id=str(uuid.uuid4()),
        username=username,
        email=email,
        password_hash=hash_password(str(uuid.uuid4())),  # Random — SSO users don't use passwords
        first_name=first_name,
        last_name=last_name,
        phone_number=phone,
        role=role,
        is_active=scim_data.get("active", True),  # Active by default — IdP controls access
        affiliation=affiliation,
        security_question_1="Provisioned via SCIM",
        security_answer_1=hash_password("scim-provisioned"),
        security_question_2="Provisioned via SCIM",
        security_answer_2=hash_password("scim-provisioned"),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user_to_scim_response(user)


# =============================================================
# PATCH /scim/v2/Users/{id} — Update User
# =============================================================
@router.patch("/Users/{user_id}")
async def scim_update_user(
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Updates a user from IdP provisioning request.

    Common operations:
      1. DEACTIVATION (most important):
         Employee leaves → IdP sends active=false
         → User can no longer login to LBBS

      2. ROLE CHANGE:
         Teacher becomes principal → IdP updates groups
         → LBBS role changes from volunteer to school_admin

      3. INFO UPDATE:
         Name change, email change, phone change

    SCIM PATCH format:
    {
      "Operations": [
        {"op": "replace", "path": "active", "value": false},
        {"op": "replace", "path": "name.familyName", "value": "NewLastName"}
      ]
    }
    """
    scim_data = await request.json()

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={
            "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
            "detail": "User not found",
            "status": "404",
        })

    # Process SCIM PATCH operations
    operations = scim_data.get("Operations", [])
    for op in operations:
        operation = op.get("op", "").lower()
        path = op.get("path", "")
        value = op.get("value")

        if operation == "replace":
            # Handle active status (most critical — controls access)
            if path == "active" or (isinstance(value, dict) and "active" in value):
                active_value = value if isinstance(value, bool) else value.get("active", True)
                user.is_active = active_value

            # Handle name changes
            elif path == "name.givenName":
                user.first_name = value
            elif path == "name.familyName":
                user.last_name = value
            elif path == "name":
                if isinstance(value, dict):
                    if "givenName" in value:
                        user.first_name = value["givenName"]
                    if "familyName" in value:
                        user.last_name = value["familyName"]

            # Handle email changes
            elif path == "emails" or path == "emails[type eq \"work\"].value":
                if isinstance(value, list):
                    user.email = value[0]["value"]
                elif isinstance(value, str):
                    user.email = value

            # Handle phone changes
            elif path == "phoneNumbers":
                if isinstance(value, list) and len(value) > 0:
                    user.phone_number = value[0]["value"]

            # Handle username changes
            elif path == "userName":
                user.username = value

            # Handle group/role changes
            elif path == "groups":
                if isinstance(value, list):
                    groups = [g.get("display", g.get("value", "")) for g in value]
                    user.role = map_groups_to_role(groups)

    db.commit()
    db.refresh(user)

    return user_to_scim_response(user)


# =============================================================
# DELETE /scim/v2/Users/{id} — Deactivate User (Deprovision)
# =============================================================
@router.delete("/Users/{user_id}", status_code=204)
async def scim_delete_user(
    user_id: str,
    db: Session = Depends(get_db),
):
    """
    Deactivates a user (soft delete).

    When called:
      Employee leaves the district
      → HR removes from Active Directory
      → Okta syncs, sees user removed
      → Okta calls DELETE on this endpoint
      → User is deactivated in LBBS
      → User can NO LONGER login (even via SSO)

    We do SOFT DELETE (is_active=False) not hard delete because:
      → Preserves audit trail
      → Historical data (surveys, donations) stays linked
      → Can be reactivated if the employee returns
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail={
            "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
            "detail": "User not found",
            "status": "404",
        })

    # Soft delete — preserve the record
    user.is_active = False
    db.commit()

    # 204 No Content — SCIM standard for successful delete
    return None


# =============================================================
# GET /scim/v2/ResourceTypes — Resource Type Discovery
# =============================================================
@router.get("/ResourceTypes")
async def get_resource_types():
    """
    Tells IdPs what resource types we support.
    Currently just Users. Could add Groups later.
    """
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": 1,
        "Resources": [
            {
                "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ResourceType"],
                "id": "User",
                "name": "User",
                "endpoint": "/scim/v2/Users",
                "description": "LBBS User Account",
                "schema": "urn:ietf:params:scim:schemas:core:2.0:User",
            }
        ],
    }


# =============================================================
# GET /scim/v2/Schemas — Schema Discovery
# =============================================================
@router.get("/Schemas")
async def get_schemas():
    """
    Returns the SCIM user schema definition.
    IdPs use this to understand what attributes we accept.
    """
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": 1,
        "Resources": [
            {
                "id": "urn:ietf:params:scim:schemas:core:2.0:User",
                "name": "User",
                "description": "LBBS User Account",
                "attributes": [
                    {"name": "userName", "type": "string", "required": True, "uniqueness": "server"},
                    {"name": "name", "type": "complex", "subAttributes": [
                        {"name": "givenName", "type": "string"},
                        {"name": "familyName", "type": "string"},
                    ]},
                    {"name": "emails", "type": "complex", "multiValued": True},
                    {"name": "phoneNumbers", "type": "complex", "multiValued": True},
                    {"name": "active", "type": "boolean"},
                    {"name": "groups", "type": "complex", "multiValued": True, "mutability": "readOnly"},
                ],
            }
        ],
    }