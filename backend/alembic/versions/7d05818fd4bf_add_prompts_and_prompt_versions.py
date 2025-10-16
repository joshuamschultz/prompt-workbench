"""add prompts and prompt_versions

Revision ID: 7d05818fd4bf
Revises: 622e625c6cfb
Create Date: 2025-10-16 08:13:40.121494

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7d05818fd4bf'
down_revision: Union[str, None] = '622e625c6cfb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create updated_at trigger function if it doesn't exist
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ language 'plpgsql';
    """)

    # Create prompts table
    op.create_table(
        'prompts',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()'), comment='Unique prompt identifier'),
        sa.Column('workspace_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='Workspace this prompt belongs to'),
        sa.Column('user_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='User who owns this prompt'),

        # Prompt content
        sa.Column('name', sa.String(255), nullable=False, comment='Prompt name'),
        sa.Column('description', sa.Text(), nullable=True, comment='Prompt description'),
        sa.Column('content', sa.Text(), nullable=False, comment='Prompt content/template'),

        # Organization
        sa.Column('tags', sa.dialects.postgresql.ARRAY(sa.Text()), nullable=False, server_default='{}', comment='Tags for organization'),

        # Model configuration
        sa.Column('model_provider', sa.String(50), nullable=False, comment='AI model provider'),
        sa.Column('model_name', sa.String(100), nullable=False, comment='Specific model name'),

        # Metadata
        sa.Column('variables', sa.dialects.postgresql.JSONB(), nullable=False, server_default='[]', comment='Auto-detected variables'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1', comment='Version number'),

        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Last update timestamp'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True, comment='Soft delete timestamp'),

        # Foreign keys
        sa.ForeignKeyConstraint(['workspace_id'], ['public.workspaces.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['auth.users.id'], ondelete='CASCADE'),

        # Check constraints
        sa.CheckConstraint("model_provider IN ('openai', 'anthropic', 'google')", name='check_model_provider'),

        schema='public'
    )

    # Create indexes for prompts table
    op.create_index('idx_prompts_workspace', 'prompts', ['workspace_id'], schema='public', postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_prompts_user', 'prompts', ['user_id'], schema='public', postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_prompts_tags', 'prompts', ['tags'], schema='public', postgresql_using='gin', postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_prompts_updated_at', 'prompts', [sa.text('updated_at DESC')], schema='public', postgresql_where=sa.text('deleted_at IS NULL'))

    # Create full-text search index
    op.execute("""
        CREATE INDEX idx_prompts_search ON public.prompts USING GIN(
            to_tsvector('english',
                COALESCE(name, '') || ' ' ||
                COALESCE(description, '') || ' ' ||
                COALESCE(content, '')
            )
        ) WHERE deleted_at IS NULL;
    """)

    # Create trigger for updated_at on prompts
    op.execute("""
        CREATE TRIGGER update_prompts_updated_at
            BEFORE UPDATE ON public.prompts
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column();
    """)

    # Create prompt_versions table
    op.create_table(
        'prompt_versions',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()'), comment='Unique version identifier'),
        sa.Column('prompt_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='Prompt this version belongs to'),

        # Version information
        sa.Column('version', sa.Integer(), nullable=False, comment='Version number'),

        # Snapshot of prompt at this version
        sa.Column('name', sa.String(255), nullable=False, comment='Prompt name at this version'),
        sa.Column('description', sa.Text(), nullable=True, comment='Prompt description at this version'),
        sa.Column('content', sa.Text(), nullable=False, comment='Prompt content at this version'),
        sa.Column('tags', sa.dialects.postgresql.ARRAY(sa.Text()), nullable=False, server_default='{}', comment='Tags at this version'),
        sa.Column('model_provider', sa.String(50), nullable=False, comment='Model provider at this version'),
        sa.Column('model_name', sa.String(100), nullable=False, comment='Model name at this version'),
        sa.Column('variables', sa.dialects.postgresql.JSONB(), nullable=False, server_default='[]', comment='Variables at this version'),

        # Audit
        sa.Column('updated_by', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='User who created this version'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Version creation timestamp'),

        # Foreign keys
        sa.ForeignKeyConstraint(['prompt_id'], ['public.prompts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['updated_by'], ['auth.users.id']),

        # Unique constraint
        sa.UniqueConstraint('prompt_id', 'version', name='unique_prompt_version'),

        schema='public'
    )

    # Create index for prompt_versions
    op.create_index('idx_prompt_versions_prompt', 'prompt_versions', ['prompt_id', sa.text('version DESC')], schema='public')


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_prompt_versions_prompt', table_name='prompt_versions', schema='public')

    # Drop tables in reverse order
    op.drop_table('prompt_versions', schema='public')

    # Drop triggers
    op.execute('DROP TRIGGER IF EXISTS update_prompts_updated_at ON public.prompts;')

    # Drop indexes
    op.execute('DROP INDEX IF EXISTS public.idx_prompts_search;')
    op.drop_index('idx_prompts_updated_at', table_name='prompts', schema='public')
    op.drop_index('idx_prompts_tags', table_name='prompts', schema='public')
    op.drop_index('idx_prompts_user', table_name='prompts', schema='public')
    op.drop_index('idx_prompts_workspace', table_name='prompts', schema='public')

    # Drop prompts table
    op.drop_table('prompts', schema='public')

    # Drop trigger function (only if not used by other tables)
    # op.execute('DROP FUNCTION IF EXISTS update_updated_at_column();')
