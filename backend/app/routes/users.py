"""
User Management Routes — Admin Endpoints
============================================
CRUD operations for user accounts. All endpoints require
LBB Admin or IT Support role.

  GET    /api/v1/users          → List all users (paginated)
  GET    /api/v1/users/{id}     → Get single user details
  PATCH  /api/v1/users/{id}     → Update user fields
  DELETE /api/v1/users/{id}     → Deactivate user (soft delete)
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate, UserListResponse
from app.schemas.auth import MessageResponse
from app.services.user_service import (
    list_users,
    get_user_by_id,
    update_user,
    deactivate_user,
)


router = APIRouter(prefix="/users", tags=["User Management"])


# ---------------------------------------------------------------
# GET /users — List all users (admin only)
# ---------------------------------------------------------------
@router.get(
    "",
    response_model=UserListResponse,
    summary="List all users",
    description="Paginated user list with optional filters. Admin only.",
)
def get_users(
    page: int = Query(default=1, ge=1, description="Page number"),
    per_page: int = Query(default=20, ge=1, le=100, description="Results per page"),
    role: str = Query(default=None, description="Filter by role"),
    is_active: bool = Query(default=None, description="Filter by active status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["lbb_admin", "it_support"])),
):
    result = list_users(db, page=page, per_page=per_page, role=role, is_active=is_active)
    return result


# ---------------------------------------------------------------
# GET /users/{user_id} — Get single user (admin only)
# ---------------------------------------------------------------
@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
    description="Returns full user profile. Admin only.",
)
def get_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["lbb_admin", "it_support"])),
):
    try:
        user = get_user_by_id(db, user_id)
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


# ---------------------------------------------------------------
# PATCH /users/{user_id} — Update user (admin only)
# ---------------------------------------------------------------
@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user",
    description="Partial update — only send fields you want to change. Admin only.",
)
def patch_user(
    user_id: str,
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["lbb_admin", "it_support"])),
):
    try:
        user = update_user(db, user_id, data)
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


# ---------------------------------------------------------------
# DELETE /users/{user_id} — Deactivate user (admin only)
# ---------------------------------------------------------------
@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="Deactivate user",
    description="Soft-deletes a user (sets is_active=False). Data is preserved.",
)
def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["lbb_admin", "it_support"])),
):
    try:
        user = deactivate_user(db, user_id)
        return MessageResponse(
            message=f"User '{user.username}' has been deactivated",
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
