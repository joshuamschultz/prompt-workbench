"""
SQLAlchemy ORM models for runs.
"""

from sqlalchemy import Column, String, Text, Integer, DateTime, UUID, Index, CheckConstraint, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.schemas.base import Base


class Run(Base):
    """Run ORM model for tracking prompt/flow execution history."""
    __tablename__ = "runs"
    __table_args__ = (
        Index('idx_runs_workspace', 'workspace_id'),
        Index('idx_runs_prompt', 'prompt_id', postgresql_where='prompt_id IS NOT NULL'),
        Index('idx_runs_user', 'user_id'),
        Index('idx_runs_status', 'status'),
        Index('idx_runs_created', 'created_at'),
        Index('idx_runs_workspace_status_created', 'workspace_id', 'status', 'created_at'),
        CheckConstraint("status IN ('running', 'completed', 'failed')", name='check_run_status'),
        CheckConstraint("prompt_id IS NOT NULL OR flow_id IS NOT NULL", name='check_run_source'),
        {'schema': 'public'}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid(),
                comment='Unique run identifier')
    workspace_id = Column(UUID(as_uuid=True), nullable=False,
                          comment='Workspace this run belongs to')
    prompt_id = Column(UUID(as_uuid=True), nullable=True,
                       comment='Prompt that was executed (if applicable)')
    flow_id = Column(UUID(as_uuid=True), nullable=True,
                     comment='Flow that was executed (if applicable, future sprint)')
    user_id = Column(UUID(as_uuid=True), nullable=False,
                     comment='User who initiated the run')

    # Execution configuration
    provider = Column(String(50), nullable=False,
                      comment='LLM provider used')
    model = Column(String(100), nullable=False,
                   comment='Model name used')

    # Input/Output
    variables = Column(JSONB, nullable=False, server_default='{}',
                       comment='Variable values used in execution')
    prompt_text = Column(Text, nullable=False,
                         comment='Final prompt text after variable injection')
    response_text = Column(Text, nullable=True,
                           comment='LLM response text')

    # Status and errors
    status = Column(String(50), nullable=False, server_default='running',
                    comment='Run status (running, completed, failed)')
    error_message = Column(Text, nullable=True,
                           comment='Error message if run failed')
    error_type = Column(String(100), nullable=True,
                        comment='Error type classification')

    # Usage tracking
    prompt_tokens = Column(Integer, nullable=True,
                           comment='Number of prompt tokens used')
    completion_tokens = Column(Integer, nullable=True,
                               comment='Number of completion tokens used')
    total_tokens = Column(Integer, nullable=True,
                          comment='Total tokens used')
    cost_usd = Column(Numeric(10, 6), nullable=True,
                      comment='Estimated cost in USD')

    # Timing
    started_at = Column(DateTime(timezone=True), server_default=func.now(),
                        comment='When the run started')
    completed_at = Column(DateTime(timezone=True), nullable=True,
                          comment='When the run completed')
    duration_ms = Column(Integer, nullable=True,
                         comment='Duration in milliseconds')

    created_at = Column(DateTime(timezone=True), server_default=func.now(),
                        comment='Creation timestamp')
