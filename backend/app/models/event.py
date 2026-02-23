"""
Event & Scheduling Models — ConOps Sections 6.5.7, 6.7.x
"""

import uuid
from datetime import datetime, date, time, timezone

from sqlalchemy import (
    Column, String, Integer, DateTime, Date, Time, Text,
    ForeignKey, Boolean, UniqueConstraint
)
from sqlalchemy.orm import relationship

from app.core.database import Base, GUID


class AcademicYear(Base):
    __tablename__ = "academic_years"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(String(20), unique=True, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    events = relationship("LBBEvent", back_populates="academic_year")

    def __repr__(self):
        return f"<AcademicYear(name={self.name}, active={self.is_active})>"


class LBBEvent(Base):
    __tablename__ = "lbb_events"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    academic_year_id = Column(GUID(), ForeignKey("academic_years.id"), nullable=False)
    event_date = Column(Date, nullable=False, index=True)
    event_time = Column(Time, nullable=True)
    status = Column(String(20), default="available", nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("academic_year_id", "event_date", name="uq_one_event_per_date_per_year"),
    )

    academic_year = relationship("AcademicYear", back_populates="events")
    registration = relationship("EventRegistration", back_populates="event", uselist=False)
    volunteer_signups = relationship("VolunteerEventSignup", back_populates="event")

    def __repr__(self):
        return f"<LBBEvent(date={self.event_date}, status={self.status})>"


class EventRegistration(Base):
    __tablename__ = "event_registrations"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    event_id = Column(GUID(), ForeignKey("lbb_events.id"), unique=True, nullable=False)
    school_id = Column(GUID(), ForeignKey("schools.id"), nullable=False)

    anticipated_students = Column(Integer, nullable=False)
    requested_time = Column(Time, nullable=True)
    special_requests = Column(Text, nullable=True)

    confirmation_sent = Column(Boolean, default=False)
    confirmation_sent_at = Column(DateTime(timezone=True), nullable=True)

    registered_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    registered_by = Column(GUID(), ForeignKey("users.id"), nullable=True)

    event = relationship("LBBEvent", back_populates="registration")
    school = relationship("School", back_populates="event_registrations")

    def __repr__(self):
        return f"<EventRegistration(event={self.event_id}, school={self.school_id})>"


class VolunteerEventSignup(Base):
    __tablename__ = "volunteer_event_signups"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    event_id = Column(GUID(), ForeignKey("lbb_events.id"), nullable=False)
    volunteer_id = Column(GUID(), ForeignKey("users.id"), nullable=False)
    class_id = Column(GUID(), ForeignKey("life_skills_classes.id"), nullable=True)

    confirmation_sent = Column(Boolean, default=False)
    reminder_14d_sent = Column(Boolean, default=False)
    reminder_4d_sent = Column(Boolean, default=False)

    signed_up_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("event_id", "volunteer_id", name="uq_one_signup_per_volunteer_per_event"),
    )

    event = relationship("LBBEvent", back_populates="volunteer_signups")

    def __repr__(self):
        class EventRegistration(Base):
            """
            A school's registration for a specific LBB event.
            Created when a school admin or LBB admin registers a school
            for an available event date.

            ConOps 6.5.10, 6.7.1: Links a school to an event date.
            ConOps 6.7.4: Triggers confirmation email to school POC.

            REAL-WORLD EXAMPLE:
                "Coronado K-8 registered for the March 15 event.
                 They expect 120 students. Confirmation email was
                 sent to their POC on February 1st."
            """
            __tablename__ = "event_registrations"

            id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

            event_id = Column(
                UUID(as_uuid=True),
                ForeignKey("lbb_events.id"),
                unique=True,  # ONLY 1 registration per event (ConOps 6.7.1)
                nullable=False,
                comment="The event date being registered for",
            )
            school_id = Column(
                UUID(as_uuid=True),
                ForeignKey("schools.id"),
                nullable=False,
                comment="The school registering for this event",
            )

            # ---------------------------------------------------------------
            # Registration-specific fields (ConOps 6.5.10)
            # ---------------------------------------------------------------
            anticipated_students = Column(
                Integer,
                nullable=False,
                comment="Expected number of students at this event",
            )
            requested_time = Column(
                Time,
                nullable=True,
                comment="School's preferred time for the event",
            )
            special_requests = Column(
                Text,
                nullable=True,
                comment="Additional requests or comments from school",
            )

            # ---------------------------------------------------------------
            # Confirmation tracking (ConOps 6.7.4)
            # ---------------------------------------------------------------
            confirmation_sent = Column(
                Boolean,
                default=False,
                comment="Whether confirmation email has been sent to school",
            )
            confirmation_sent_at = Column(
                DateTime(timezone=True),
                nullable=True,
                comment="When the confirmation email was sent",
            )

            registered_at = Column(
                DateTime(timezone=True),
                default=lambda: datetime.now(timezone.utc),
            )
            registered_by = Column(
                UUID(as_uuid=True),
                ForeignKey("users.id"),
                nullable=True,
                comment="User who registered this school (admin or school admin)",
            )

            # Relationships
            event = relationship("LBBEvent", back_populates="registration")
            school = relationship("School", back_populates="event_registrations")

            def __repr__(self):
                return f"<EventRegistration(event={self.event_id}, school={self.school_id})>"

        class VolunteerEventSignup(Base):
            """
            A volunteer's signup to teach at a specific LBB event.
            Multiple volunteers can sign up for the same event (each
            teaching a different life skills class).

            ConOps 6.7.3: Triggers confirmation email to volunteer.
            ConOps 6.7.6: System sends reminders at 14 days and 4 days.

            REAL-WORLD EXAMPLE:
                "Dr. Smith signed up to teach Budgeting at the March 15 event.
                 Confirmation sent. 14-day reminder sent on March 1.
                 4-day reminder will send on March 11."
            """
            __tablename__ = "volunteer_event_signups"

            id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

            event_id = Column(
                UUID(as_uuid=True),
                ForeignKey("lbb_events.id"),
                nullable=False,
                comment="Which LBB event the volunteer is signing up for",
            )
            volunteer_id = Column(
                UUID(as_uuid=True),
                ForeignKey("users.id"),
                nullable=False,
                comment="The volunteer user signing up",
            )
            class_id = Column(
                UUID(as_uuid=True),
                ForeignKey("life_skills_classes.id"),
                nullable=True,
                comment="Which life skills class the volunteer will teach",
            )

            # ---------------------------------------------------------------
            # Confirmation & Reminder tracking (ConOps 6.7.3, 6.7.6)
            # ---------------------------------------------------------------
            confirmation_sent = Column(
                Boolean,
                default=False,
                comment="Whether confirmation email has been sent to volunteer",
            )
            reminder_14d_sent = Column(
                Boolean,
                default=False,
                comment="Whether 14-day reminder has been sent (ConOps 6.7.6)",
            )
            reminder_4d_sent = Column(
                Boolean,
                default=False,
                comment="Whether 4-day reminder has been sent (ConOps 6.7.6)",
            )

            signed_up_at = Column(
                DateTime(timezone=True),
                default=lambda: datetime.now(timezone.utc),
            )

            # ---------------------------------------------------------------
            # Unique constraint: volunteer can only sign up once per event
            # ---------------------------------------------------------------
            # Without this, a volunteer could accidentally sign up twice
            # for the same event. The database prevents it.
            __table_args__ = (
                UniqueConstraint(
                    "event_id", "volunteer_id",
                    name="uq_one_signup_per_volunteer_per_event",
                ),
            )

            # Relationships
            event = relationship("LBBEvent", back_populates="volunteer_signups")

            def __repr__(self):
                return f"<VolunteerSignup(event={self.event_id}, volunteer={self.volunteer_id})>"

