"""
User-related database models.

This module defines the Profile model which extends the Supabase auth.users table.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship

from app.schemas.base import Base


class Profile(Base):
    """
    Profile model that extends Supabase auth.users.

    This table is automatically populated by a database trigger when a new user
    is created in the auth.users table.

    Attributes:
        id: User ID (references auth.users.id)
        email: User's email address
        created_at: Timestamp when profile was created
        updated_at: Timestamp when profile was last updated
        workspaces: Relationship to user's workspaces
    """
    __tablename__ = "profiles"
    __table_args__ = {"schema": "public"}

    id = Column(
        PGUUID(as_uuid=True),
        primary_key=True,
        # Note: Foreign key to auth.users is handled by Supabase
        # ForeignKey("auth.users.id", ondelete="CASCADE"),
        comment="User ID (references auth.users.id)"
    )
    email = Column(
        String,
        nullable=True,
        comment="User's email address"
    )
    created_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
        comment="Timestamp when profile was created"
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        comment="Timestamp when profile was last updated"
    )

    # Relationships
    workspaces = relationship(
        "Workspace",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Profile(id={self.id}, email={self.email})>"
