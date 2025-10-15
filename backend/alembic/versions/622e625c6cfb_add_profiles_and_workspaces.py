"""add profiles and workspaces

Revision ID: 622e625c6cfb
Revises: 90e00829c13c
Create Date: 2025-10-15 13:01:30.475879

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '622e625c6cfb'
down_revision: Union[str, None] = '90e00829c13c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create profiles table
    op.create_table(
        'profiles',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='User ID (references auth.users.id)'),
        sa.Column('email', sa.String(), nullable=True, comment="User's email address"),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, comment='Timestamp when profile was created'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, comment='Timestamp when profile was last updated'),
        sa.PrimaryKeyConstraint('id'),
        schema='public'
    )

    # Create workspaces table
    op.create_table(
        'workspaces',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='Unique workspace identifier'),
        sa.Column('name', sa.String(), nullable=False, comment='Workspace name'),
        sa.Column('user_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False, comment='ID of the user who owns this workspace'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, comment='Timestamp when workspace was created'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, comment='Timestamp when workspace was last updated'),
        sa.ForeignKeyConstraint(['user_id'], ['public.profiles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='public'
    )

    # Create index on user_id for faster queries
    op.create_index(op.f('ix_workspaces_user_id'), 'workspaces', ['user_id'], schema='public')


def downgrade() -> None:
    # Drop index
    op.drop_index(op.f('ix_workspaces_user_id'), table_name='workspaces', schema='public')

    # Drop tables in reverse order (due to foreign key constraints)
    op.drop_table('workspaces', schema='public')
    op.drop_table('profiles', schema='public')
