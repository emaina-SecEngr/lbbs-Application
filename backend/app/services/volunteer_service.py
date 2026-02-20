"""
Volunteer & Life Skills Class Service
=========================================
Business logic for:
  - Volunteer profile CRUD
  - Life skills class catalog management

ConOps references:
  5.3: Volunteer profiles with organization and bio
  5.5: Life skills classes with equipment and logistics
  6.5.9: Admin manages the class catalog
  6.6.5: Volunteers manage their own profiles
"""

from sqlalchemy.orm import Session

from app.models.user import User
from app.models.life_skills_class import VolunteerProfile, LifeSkillsClass
from app.schemas.volunteer import (
    VolunteerProfileCreate,
    VolunteerProfileUpdate,
    LifeSkillsClassCreate,
    LifeSkillsClassUpdate,
)


# ===============================================================
# Volunteer Profile Operations
# ===============================================================

def create_volunteer_profile(
    db: Session, user_id: str, data: VolunteerProfileCreate
) -> VolunteerProfile:
    """
    Create a volunteer profile for a user.
    Each user can only have ONE profile (enforced by unique constraint).
    """
    # Verify user exists and is a volunteer
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError("User not found")
    if user.role != "volunteer":
        raise ValueError("Only volunteers can have volunteer profiles")

    # Check if profile already exists
    existing = db.query(VolunteerProfile).filter(
        VolunteerProfile.user_id == user_id
    ).first()
    if existing:
        raise ValueError("Volunteer profile already exists for this user")

    profile = VolunteerProfile(
        user_id=user_id,
        organization=data.organization,
        bio=data.bio,
        special_requirements=data.special_requirements,
        is_available=data.is_available,
    )

    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def get_volunteer_profile(db: Session, user_id: str) -> VolunteerProfile:
    """Get a volunteer's profile by their user ID."""
    profile = db.query(VolunteerProfile).filter(
        VolunteerProfile.user_id == user_id
    ).first()
    if not profile:
        raise ValueError("Volunteer profile not found")
    return profile


def update_volunteer_profile(
    db: Session, user_id: str, data: VolunteerProfileUpdate
) -> VolunteerProfile:
    """Update a volunteer's profile. Only sent fields are changed."""
    profile = db.query(VolunteerProfile).filter(
        VolunteerProfile.user_id == user_id
    ).first()
    if not profile:
        raise ValueError("Volunteer profile not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return profile


def list_available_volunteers(db: Session) -> list:
    """
    List all volunteers who are available.
    Joins with User table to get name info.
    """
    profiles = db.query(VolunteerProfile).filter(
        VolunteerProfile.is_available == True
    ).all()
    return profiles


# ===============================================================
# Life Skills Class Operations
# ===============================================================

def create_life_skills_class(
    db: Session, data: LifeSkillsClassCreate
) -> LifeSkillsClass:
    """
    Create a new life skills class in the catalog.
    Validates that the lead volunteer exists and has the volunteer role.
    """
    # Verify lead volunteer exists
    volunteer = db.query(User).filter(
        User.id == data.lead_volunteer_id
    ).first()
    if not volunteer:
        raise ValueError("Lead volunteer not found")
    if volunteer.role != "volunteer":
        raise ValueError("Lead must have the volunteer role")

    # Check for duplicate class name
    existing = db.query(LifeSkillsClass).filter(
        LifeSkillsClass.class_name == data.class_name
    ).first()
    if existing:
        raise ValueError(f"Class '{data.class_name}' already exists")

    lsc = LifeSkillsClass(
        class_name=data.class_name,
        lead_volunteer_id=data.lead_volunteer_id,
        description=data.description,
        other_volunteers=data.other_volunteers,
        special_logistics=data.special_logistics,
        equipment_by_professional=data.equipment_by_professional,
        equipment_by_lbb=data.equipment_by_lbb,
        max_students=data.max_students,
        recommended_take_home_item=data.recommended_take_home_item,
        volunteer_take_home_item=data.volunteer_take_home_item,
        other_requirements=data.other_requirements,
    )

    db.add(lsc)
    db.commit()
    db.refresh(lsc)
    return lsc


def list_life_skills_classes(db: Session) -> dict:
    """List all life skills classes in the catalog."""
    classes = db.query(LifeSkillsClass).order_by(
        LifeSkillsClass.class_name.asc()
    ).all()
    return {"classes": classes, "total": len(classes)}


def get_life_skills_class(db: Session, class_id: str) -> LifeSkillsClass:
    """Get a single life skills class by ID."""
    lsc = db.query(LifeSkillsClass).filter(
        LifeSkillsClass.id == class_id
    ).first()
    if not lsc:
        raise ValueError("Life skills class not found")
    return lsc


def update_life_skills_class(
    db: Session, class_id: str, data: LifeSkillsClassUpdate
) -> LifeSkillsClass:
    """Partial update of a life skills class."""
    lsc = db.query(LifeSkillsClass).filter(
        LifeSkillsClass.id == class_id
    ).first()
    if not lsc:
        raise ValueError("Life skills class not found")

    update_data = data.model_dump(exclude_unset=True)

    # If changing lead volunteer, verify they exist
    if "lead_volunteer_id" in update_data:
        volunteer = db.query(User).filter(
            User.id == update_data["lead_volunteer_id"]
        ).first()
        if not volunteer:
            raise ValueError("Lead volunteer not found")
        if volunteer.role != "volunteer":
            raise ValueError("Lead must have the volunteer role")

    for field, value in update_data.items():
        setattr(lsc, field, value)

    db.commit()
    db.refresh(lsc)
    return lsc


def delete_life_skills_class(db: Session, class_id: str) -> LifeSkillsClass:
    """Delete a life skills class from the catalog."""
    lsc = db.query(LifeSkillsClass).filter(
        LifeSkillsClass.id == class_id
    ).first()
    if not lsc:
        raise ValueError("Life skills class not found")

    db.delete(lsc)
    db.commit()
    return lsc
