"""add_api_keys_and_runs_tables

Revision ID: acf7210ece1a
Revises: c97f9af6b046
Create Date: 2025-10-17 12:39:05.671737

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'acf7210ece1a'
down_revision: Union[str, None] = 'c97f9af6b046'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create api_keys table
    op.create_table(
        'api_keys',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()'), comment='Unique API key identifier'),
        sa.Column('workspace_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='Workspace this API key belongs to'),
        sa.Column('provider', sa.String(50), nullable=False, comment='LLM provider (openai, anthropic, google)'),
        sa.Column('name', sa.String(255), nullable=False, comment='User-friendly name for the API key'),
        sa.Column('encrypted_key', sa.Text(), nullable=False, comment='AES-256 encrypted API key'),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default='false', comment='Whether this is the default key for the provider'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true', comment='Whether the key is active'),
        sa.Column('connection_status', sa.String(50), nullable=True, comment='Connection test status (active, error, untested)'),
        sa.Column('last_tested_at', sa.DateTime(timezone=True), nullable=True, comment='When the connection was last tested'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Last update timestamp'),

        # Foreign keys
        sa.ForeignKeyConstraint(['workspace_id'], ['public.workspaces.id'], ondelete='CASCADE'),

        # Check constraints
        sa.CheckConstraint("provider IN ('openai', 'anthropic', 'google')", name='check_api_key_provider'),
        sa.CheckConstraint("connection_status IS NULL OR connection_status IN ('active', 'error', 'untested')", name='check_connection_status'),

        schema='public'
    )

    # Create indexes for api_keys
    op.create_index('idx_api_keys_workspace_provider', 'api_keys', ['workspace_id', 'provider'], schema='public')
    op.create_index('idx_api_keys_workspace_default', 'api_keys', ['workspace_id', 'provider', 'is_default'],
                    schema='public', postgresql_where=sa.text('is_default = true'))

    # Create trigger for updated_at on api_keys
    op.execute("""
        CREATE TRIGGER update_api_keys_updated_at
            BEFORE UPDATE ON public.api_keys
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column();
    """)

    # Create runs table
    op.create_table(
        'runs',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()'), comment='Unique run identifier'),
        sa.Column('workspace_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='Workspace this run belongs to'),
        sa.Column('prompt_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=True, comment='Prompt that was executed (if applicable)'),
        sa.Column('flow_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=True, comment='Flow that was executed (if applicable, future sprint)'),
        sa.Column('user_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='User who initiated the run'),

        # Execution configuration
        sa.Column('provider', sa.String(50), nullable=False, comment='LLM provider used'),
        sa.Column('model', sa.String(100), nullable=False, comment='Model name used'),

        # Input/Output
        sa.Column('variables', sa.dialects.postgresql.JSONB(), nullable=False, server_default='{}', comment='Variable values used in execution'),
        sa.Column('prompt_text', sa.Text(), nullable=False, comment='Final prompt text after variable injection'),
        sa.Column('response_text', sa.Text(), nullable=True, comment='LLM response text'),

        # Status and errors
        sa.Column('status', sa.String(50), nullable=False, server_default='running', comment='Run status (running, completed, failed)'),
        sa.Column('error_message', sa.Text(), nullable=True, comment='Error message if run failed'),
        sa.Column('error_type', sa.String(100), nullable=True, comment='Error type classification'),

        # Usage tracking
        sa.Column('prompt_tokens', sa.Integer(), nullable=True, comment='Number of prompt tokens used'),
        sa.Column('completion_tokens', sa.Integer(), nullable=True, comment='Number of completion tokens used'),
        sa.Column('total_tokens', sa.Integer(), nullable=True, comment='Total tokens used'),
        sa.Column('cost_usd', sa.Numeric(10, 6), nullable=True, comment='Estimated cost in USD'),

        # Timing
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='When the run started'),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True, comment='When the run completed'),
        sa.Column('duration_ms', sa.Integer(), nullable=True, comment='Duration in milliseconds'),

        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Creation timestamp'),

        # Foreign keys
        sa.ForeignKeyConstraint(['workspace_id'], ['public.workspaces.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['prompt_id'], ['public.prompts.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['auth.users.id'], ondelete='CASCADE'),

        # Check constraints
        sa.CheckConstraint("status IN ('running', 'completed', 'failed')", name='check_run_status'),
        sa.CheckConstraint("prompt_id IS NOT NULL OR flow_id IS NOT NULL", name='check_run_source'),

        schema='public'
    )

    # Create indexes for runs
    op.create_index('idx_runs_workspace', 'runs', ['workspace_id'], schema='public')
    op.create_index('idx_runs_prompt', 'runs', ['prompt_id'], schema='public', postgresql_where=sa.text('prompt_id IS NOT NULL'))
    op.create_index('idx_runs_user', 'runs', ['user_id'], schema='public')
    op.create_index('idx_runs_status', 'runs', ['status'], schema='public')
    op.create_index('idx_runs_created', 'runs', [sa.text('created_at DESC')], schema='public')
    op.create_index('idx_runs_workspace_status_created', 'runs', ['workspace_id', 'status', sa.text('created_at DESC')], schema='public')


def downgrade() -> None:
    # Drop indexes for runs
    op.drop_index('idx_runs_workspace_status_created', table_name='runs', schema='public')
    op.drop_index('idx_runs_created', table_name='runs', schema='public')
    op.drop_index('idx_runs_status', table_name='runs', schema='public')
    op.drop_index('idx_runs_user', table_name='runs', schema='public')
    op.drop_index('idx_runs_prompt', table_name='runs', schema='public')
    op.drop_index('idx_runs_workspace', table_name='runs', schema='public')

    # Drop runs table
    op.drop_table('runs', schema='public')

    # Drop trigger for api_keys
    op.execute('DROP TRIGGER IF EXISTS update_api_keys_updated_at ON public.api_keys;')

    # Drop indexes for api_keys
    op.drop_index('idx_api_keys_workspace_default', table_name='api_keys', schema='public')
    op.drop_index('idx_api_keys_workspace_provider', table_name='api_keys', schema='public')

    # Drop api_keys table
    op.drop_table('api_keys', schema='public')
