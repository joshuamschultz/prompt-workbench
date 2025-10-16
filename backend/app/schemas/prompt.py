"""
SQLAlchemy ORM models for prompts.
"""

from sqlalchemy import Column, String, Text, Integer, DateTime, UUID, ARRAY, Index, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.schemas.base import Base


class Prompt(Base):
    """Prompt ORM model."""
    __tablename__ = "prompts"
    __table_args__ = (
        Index('idx_prompts_workspace', 'workspace_id'),
        Index('idx_prompts_user', 'user_id'),
        Index('idx_prompts_tags', 'tags', postgresql_using='gin'),
        Index('idx_prompts_updated_at', 'updated_at'),
        {'schema': 'public'}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    workspace_id = Column(UUID(as_uuid=True), nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)

    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    content = Column(Text, nullable=False)

    tags = Column(ARRAY(Text), default=list, server_default='{}')

    variables = Column(JSONB, default=list, server_default='[]')
    version = Column(Integer, default=1, server_default='1')

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)


class PromptVersion(Base):
    """Prompt version history ORM model."""
    __tablename__ = "prompt_versions"
    __table_args__ = (
        Index('idx_prompt_versions_prompt', 'prompt_id', 'version'),
        {'schema': 'public'}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    prompt_id = Column(UUID(as_uuid=True), nullable=False)

    version = Column(Integer, nullable=False)

    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    content = Column(Text, nullable=False)
    tags = Column(ARRAY(Text), default=list, server_default='{}')
    variables = Column(JSONB, default=list, server_default='[]')

    updated_by = Column(UUID(as_uuid=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())
