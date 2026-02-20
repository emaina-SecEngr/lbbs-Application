"""
Event Service — Scheduling Business Logic
=============================================
Handles all event scheduling operations:
  - Academic year CRUD
  - Event date management with status transitions
  - School registration (one school per event)
  - Volunteer signup with duplicate prevention

STATUS FLOW:
  available → reserved (when school registers)
  reserved → completed (after event happens)
  reserved → cancelled (if event is cancelled)
  available → cancelled (if event is cancelled before registration)
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.event import (
    AcademicYear,
    LBBEvent,
    EventRegistration,
    VolunteerEventSignup,
)
from app.schemas.event import (
    AcademicYearCreate,
    EventCreate,
    EventUpdate,
    EventRegistrationCreate,
    VolunteerSignupCreate,
)


# ===============================================================
# Academic Year Operations
# ===============================================================

def create_academic_year(db: Session, data: AcademicYearCreate) -> AcademicYear:
    """
    Create a new academic year (e.g., 2025-2026).
    Validates that end_date is after start_date.
    """
    if data.end_date <= data.start_date:
        raise ValueError("End date must be after start date")

    # Check for duplicate name
    existing = db.query(AcademicYear).filter(
        AcademicYear.name == data.name
    ).first()
    if existing:
        raise ValueError(f"Academic year '{data.name}' already exists")

    year = AcademicYear(
        name=data.name,
        start_date=data.start_date,
        end_date=data.end_date,
        is_active=data.is_active,
    )

    db.add(year)
    db.commit()
    db.refresh(year)
    return year


def list_academic_years(db: Session) -> list:
    """Return all academic years, most recent first."""
    return db.query(AcademicYear).order_by(AcademicYear.start_date.desc()).all()


# ===============================================================
# Event Operations
# ===============================================================

def create_event(db: Session, data: EventCreate) -> LBBEvent:
    """
    Create a new available event date.
    The UniqueConstraint in the model prevents duplicate
    dates within the same academic year.
    """
    # Verify the academic year exists
    year = db.query(AcademicYear).filter(
        AcademicYear.id == data.academic_year_id
    ).first()
    if not year:
        raise ValueError("Academic year not found")

    # Check if date falls within the academic year range
    if data.event_date < year.start_date or data.event_date > year.end_date:
        raise ValueError(
            f"Event date must be between {year.start_date} and {year.end_date}"
        )

    event = LBBEvent(
        academic_year_id=data.academic_year_id,
        event_date=data.event_date,
        event_time=data.event_time,
        status="available",
        notes=data.notes,
    )

    try:
        db.add(event)
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise ValueError("An event already exists on this date for this academic year")


def list_events(
    db: Session,
    academic_year_id: str = None,
    status: str = None,
) -> dict:
    """
    List events with optional filters.
    Returns events sorted by date ascending.
    """
    query = db.query(LBBEvent)

    if academic_year_id:
        query = query.filter(LBBEvent.academic_year_id == academic_year_id)
    if status:
        query = query.filter(LBBEvent.status == status)

    events = query.order_by(LBBEvent.event_date.asc()).all()
    total = len(events)

    return {"events": events, "total": total}


def get_event_by_id(db: Session, event_id: str) -> LBBEvent:
    """Get a single event by ID."""
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")
    return event


def update_event(db: Session, event_id: str, data: EventUpdate) -> LBBEvent:
    """
    Update event fields. Only sent fields are changed.
    Validates status transitions.
    """
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")

    update_data = data.model_dump(exclude_unset=True)

    # Validate status transition if status is being changed
    if "status" in update_data:
        valid_transitions = {
            "available": ["reserved", "cancelled"],
            "reserved": ["completed", "cancelled"],
            "completed": [],
            "cancelled": [],
        }
        new_status = update_data["status"]
        allowed = valid_transitions.get(event.status, [])
        if new_status != event.status and new_status not in allowed:
            raise ValueError(
                f"Cannot change status from '{event.status}' to '{new_status}'. "
                f"Allowed: {allowed}"
            )

    for field, value in update_data.items():
        setattr(event, field, value)

    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event_id: str) -> LBBEvent:
    """Cancel an event (set status to cancelled)."""
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")

    if event.status == "completed":
        raise ValueError("Cannot cancel a completed event")

    event.status = "cancelled"
    db.commit()
    db.refresh(event)
    return event


# ===============================================================
# School Registration
# ===============================================================

def register_school_for_event(
    db: Session,
    event_id: str,
    data: EventRegistrationCreate,
    registered_by_id: str,
) -> EventRegistration:
    """
    Register a school for an event date.

    ConOps 6.7.1: Only ONE school per event.
    The unique constraint on event_id in the model enforces this,
    but we also check in code for a better error message.

    Steps:
    1. Verify event exists and is available
    2. Check no school is already registered
    3. Create registration
    4. Change event status to 'reserved'
    """
    # Step 1: Verify event
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")
    if event.status != "available":
        raise ValueError(f"Event is not available (current status: {event.status})")

    # Step 2: Check for existing registration
    existing = db.query(EventRegistration).filter(
        EventRegistration.event_id == event_id
    ).first()
    if existing:
        raise ValueError("Another school is already registered for this event")

    # Step 3: Create registration
    registration = EventRegistration(
        event_id=event_id,
        school_id=data.school_id,
        anticipated_students=data.anticipated_students,
        requested_time=data.requested_time,
        special_requests=data.special_requests,
        registered_by=registered_by_id,
    )

    # Step 4: Update event status
    event.status = "reserved"

    db.add(registration)
    db.commit()
    db.refresh(registration)
    return registration


# ===============================================================
# Volunteer Signup
# ===============================================================

def signup_volunteer_for_event(
    db: Session,
    event_id: str,
    volunteer_id: str,
    data: VolunteerSignupCreate,
) -> VolunteerEventSignup:
    """
    Sign up a volunteer for an event.

    The UniqueConstraint (event_id, volunteer_id) prevents
    double signups, but we check in code for a better message.

    ConOps 6.7.6: Reminder flags start as False. A background
    job (future sprint) will flip them when reminders are sent.
    """
    # Verify event exists and is reserved (school must register first)
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")
    if event.status not in ("available", "reserved"):
        raise ValueError(f"Cannot sign up for event (status: {event.status})")

    # Check for duplicate signup
    existing = db.query(VolunteerEventSignup).filter(
        and_(
            VolunteerEventSignup.event_id == event_id,
            VolunteerEventSignup.volunteer_id == volunteer_id,
        )
    ).first()
    if existing:
        raise ValueError("You are already signed up for this event")

    signup = VolunteerEventSignup(
        event_id=event_id,
        volunteer_id=volunteer_id,
        class_id=data.class_id,
    )

    db.add(signup)
    db.commit()
    db.refresh(signup)
    return signup
"""
Event Service — Scheduling Business Logic
=============================================
Handles all event scheduling operations:
  - Academic year CRUD
  - Event date management with status transitions
  - School registration (one school per event)
  - Volunteer signup with duplicate prevention

STATUS FLOW:
  available → reserved (when school registers)
  reserved → completed (after event happens)
  reserved → cancelled (if event is cancelled)
  available → cancelled (if event is cancelled before registration)
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.event import (
    AcademicYear,
    LBBEvent,
    EventRegistration,
    VolunteerEventSignup,
)
from app.schemas.event import (
    AcademicYearCreate,
    EventCreate,
    EventUpdate,
    EventRegistrationCreate,
    VolunteerSignupCreate,
)


# ===============================================================
# Academic Year Operations
# ===============================================================

def create_academic_year(db: Session, data: AcademicYearCreate) -> AcademicYear:
    """
    Create a new academic year (e.g., 2025-2026).
    Validates that end_date is after start_date.
    """
    if data.end_date <= data.start_date:
        raise ValueError("End date must be after start date")

    # Check for duplicate name
    existing = db.query(AcademicYear).filter(
        AcademicYear.name == data.name
    ).first()
    if existing:
        raise ValueError(f"Academic year '{data.name}' already exists")

    year = AcademicYear(
        name=data.name,
        start_date=data.start_date,
        end_date=data.end_date,
        is_active=data.is_active,
    )

    db.add(year)
    db.commit()
    db.refresh(year)
    return year


def list_academic_years(db: Session) -> list:
    """Return all academic years, most recent first."""
    return db.query(AcademicYear).order_by(AcademicYear.start_date.desc()).all()


# ===============================================================
# Event Operations
# ===============================================================

def create_event(db: Session, data: EventCreate) -> LBBEvent:
    """
    Create a new available event date.
    The UniqueConstraint in the model prevents duplicate
    dates within the same academic year.
    """
    # Verify the academic year exists
    year = db.query(AcademicYear).filter(
        AcademicYear.id == data.academic_year_id
    ).first()
    if not year:
        raise ValueError("Academic year not found")

    # Check if date falls within the academic year range
    if data.event_date < year.start_date or data.event_date > year.end_date:
        raise ValueError(
            f"Event date must be between {year.start_date} and {year.end_date}"
        )

    event = LBBEvent(
        academic_year_id=data.academic_year_id,
        event_date=data.event_date,
        event_time=data.event_time,
        status="available",
        notes=data.notes,
    )

    try:
        db.add(event)
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise ValueError("An event already exists on this date for this academic year")


def list_events(
    db: Session,
    academic_year_id: str = None,
    status: str = None,
) -> dict:
    """
    List events with optional filters.
    Returns events sorted by date ascending.
    """
    query = db.query(LBBEvent)

    if academic_year_id:
        query = query.filter(LBBEvent.academic_year_id == academic_year_id)
    if status:
        query = query.filter(LBBEvent.status == status)

    events = query.order_by(LBBEvent.event_date.asc()).all()
    total = len(events)

    return {"events": events, "total": total}


def get_event_by_id(db: Session, event_id: str) -> LBBEvent:
    """Get a single event by ID."""
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")
    return event


def update_event(db: Session, event_id: str, data: EventUpdate) -> LBBEvent:
    """
    Update event fields. Only sent fields are changed.
    Validates status transitions.
    """
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")

    update_data = data.model_dump(exclude_unset=True)

    # Validate status transition if status is being changed
    if "status" in update_data:
        valid_transitions = {
            "available": ["reserved", "cancelled"],
            "reserved": ["completed", "cancelled"],
            "completed": [],
            "cancelled": [],
        }
        new_status = update_data["status"]
        allowed = valid_transitions.get(event.status, [])
        if new_status != event.status and new_status not in allowed:
            raise ValueError(
                f"Cannot change status from '{event.status}' to '{new_status}'. "
                f"Allowed: {allowed}"
            )

    for field, value in update_data.items():
        setattr(event, field, value)

    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event_id: str) -> LBBEvent:
    """Cancel an event (set status to cancelled)."""
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")

    if event.status == "completed":
        raise ValueError("Cannot cancel a completed event")

    event.status = "cancelled"
    db.commit()
    db.refresh(event)
    return event


# ===============================================================
# School Registration
# ===============================================================

def register_school_for_event(
    db: Session,
    event_id: str,
    data: EventRegistrationCreate,
    registered_by_id: str,
) -> EventRegistration:
    """
    Register a school for an event date.

    ConOps 6.7.1: Only ONE school per event.
    The unique constraint on event_id in the model enforces this,
    but we also check in code for a better error message.

    Steps:
    1. Verify event exists and is available
    2. Check no school is already registered
    3. Create registration
    4. Change event status to 'reserved'
    """
    # Step 1: Verify event
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")
    if event.status != "available":
        raise ValueError(f"Event is not available (current status: {event.status})")

    # Step 2: Check for existing registration
    existing = db.query(EventRegistration).filter(
        EventRegistration.event_id == event_id
    ).first()
    if existing:
        raise ValueError("Another school is already registered for this event")

    # Step 3: Create registration
    registration = EventRegistration(
        event_id=event_id,
        school_id=data.school_id,
        anticipated_students=data.anticipated_students,
        requested_time=data.requested_time,
        special_requests=data.special_requests,
        registered_by=registered_by_id,
    )

    # Step 4: Update event status
    event.status = "reserved"

    db.add(registration)
    db.commit()
    db.refresh(registration)
    return registration


# ===============================================================
# Volunteer Signup
# ===============================================================

def signup_volunteer_for_event(
    db: Session,
    event_id: str,
    volunteer_id: str,
    data: VolunteerSignupCreate,
) -> VolunteerEventSignup:
    """
    Sign up a volunteer for an event.

    The UniqueConstraint (event_id, volunteer_id) prevents
    double signups, but we check in code for a better message.

    ConOps 6.7.6: Reminder flags start as False. A background
    job (future sprint) will flip them when reminders are sent.
    """
    # Verify event exists and is reserved (school must register first)
    event = db.query(LBBEvent).filter(LBBEvent.id == event_id).first()
    if not event:
        raise ValueError("Event not found")
    if event.status not in ("available", "reserved"):
        raise ValueError(f"Cannot sign up for event (status: {event.status})")

    # Check for duplicate signup
    existing = db.query(VolunteerEventSignup).filter(
        and_(
            VolunteerEventSignup.event_id == event_id,
            VolunteerEventSignup.volunteer_id == volunteer_id,
        )
    ).first()
    if existing:
        raise ValueError("You are already signed up for this event")

    signup = VolunteerEventSignup(
        event_id=event_id,
        volunteer_id=volunteer_id,
        class_id=data.class_id,
    )

    db.add(signup)
    db.commit()
    db.refresh(signup)
    return signup