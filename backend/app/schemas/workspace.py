"""
Workspace-related database models.

This module defines the Workspace model which represents user workspaces.
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship

from app.schemas.base import Base


class Workspace(Base):
    """
    Workspace model representing a user's workspace.

    Each user can have multiple workspaces for organizing their prompts and projects.
    A default workspace is automatically created when a user signs up.

    Attributes:
        id: Unique workspace identifier
        name: Workspace name
        user_id: ID of the user who owns this workspace
        created_at: Timestamp when workspace was created
        updated_at: Timestamp when workspace was last updated
        user: Relationship to the user (Profile)
    """
    __tablename__ = "workspaces"
    __table_args__ = {"schema": "public"}

    id = Column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        comment="Unique workspace identifier"
    )
    name = Column(
        String,
        nullable=False,
        comment="Workspace name"
    )
    user_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("public.profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID of the user who owns this workspace"
    )
    created_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
        comment="Timestamp when workspace was created"
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        comment="Timestamp when workspace was last updated"
    )

    # Relationships
    user = relationship(
        "Profile",
        back_populates="workspaces",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Workspace(id={self.id}, name={self.name}, user_id={self.user_id})>"
