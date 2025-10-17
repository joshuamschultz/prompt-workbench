"""
SQLAlchemy ORM models for API keys.
"""

from sqlalchemy import Column, String, Text, Boolean, DateTime, UUID, Index, CheckConstraint
from sqlalchemy.sql import func
from app.schemas.base import Base


class APIKey(Base):
    """API Key ORM model for storing encrypted LLM provider API keys."""
    __tablename__ = "api_keys"
    __table_args__ = (
        Index('idx_api_keys_workspace_provider', 'workspace_id', 'provider'),
        Index('idx_api_keys_workspace_default', 'workspace_id', 'provider', 'is_default',
              postgresql_where='is_default = true'),
        CheckConstraint("provider IN ('openai', 'anthropic', 'google')", name='check_api_key_provider'),
        CheckConstraint("connection_status IS NULL OR connection_status IN ('active', 'error', 'untested')",
                        name='check_connection_status'),
        {'schema': 'public'}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid(),
                comment='Unique API key identifier')
    workspace_id = Column(UUID(as_uuid=True), nullable=False,
                          comment='Workspace this API key belongs to')
    provider = Column(String(50), nullable=False,
                      comment='LLM provider (openai, anthropic, google)')
    name = Column(String(255), nullable=False,
                  comment='User-friendly name for the API key')
    encrypted_key = Column(Text, nullable=False,
                           comment='AES-256 encrypted API key')
    is_default = Column(Boolean, nullable=False, server_default='false',
                        comment='Whether this is the default key for the provider')
    is_active = Column(Boolean, nullable=False, server_default='true',
                       comment='Whether the key is active')
    connection_status = Column(String(50), nullable=True,
                               comment='Connection test status (active, error, untested)')
    last_tested_at = Column(DateTime(timezone=True), nullable=True,
                            comment='When the connection was last tested')
    created_at = Column(DateTime(timezone=True), server_default=func.now(),
                        comment='Creation timestamp')
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
                        comment='Last update timestamp')
