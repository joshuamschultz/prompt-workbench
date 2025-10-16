"""remove_model_provider_and_model_name

Revision ID: c97f9af6b046
Revises: 7d05818fd4bf
Create Date: 2025-10-16 09:42:30.470543

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c97f9af6b046'
down_revision: Union[str, None] = '7d05818fd4bf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop check constraint first
    op.drop_constraint('check_model_provider', 'prompts', schema='public', type_='check')

    # Remove model_provider and model_name columns from prompts table
    op.drop_column('prompts', 'model_provider', schema='public')
    op.drop_column('prompts', 'model_name', schema='public')

    # Remove model_provider and model_name columns from prompt_versions table
    op.drop_column('prompt_versions', 'model_provider', schema='public')
    op.drop_column('prompt_versions', 'model_name', schema='public')


def downgrade() -> None:
    # Add model columns back to prompts table
    op.add_column('prompts', sa.Column('model_provider', sa.String(50), nullable=True), schema='public')
    op.add_column('prompts', sa.Column('model_name', sa.String(100), nullable=True), schema='public')

    # Add model columns back to prompt_versions table
    op.add_column('prompt_versions', sa.Column('model_provider', sa.String(50), nullable=True), schema='public')
    op.add_column('prompt_versions', sa.Column('model_name', sa.String(100), nullable=True), schema='public')

    # Re-add check constraint
    op.create_check_constraint(
        'check_model_provider',
        'prompts',
        "model_provider IN ('openai', 'anthropic', 'google')",
        schema='public'
    )
