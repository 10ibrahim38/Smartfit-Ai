"""sprint 2: store staff and invites (AM-06)

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-21 22:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0006'
down_revision: Union[str, None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# One enum type used by both tables: created once here, so PostgreSQL doesn't try to create it twice.
ROLE = postgresql.ENUM('MERCHANDISER', name='staffrole', create_type=False)


def upgrade() -> None:
    if op.get_bind().dialect.name == 'postgresql':
        postgresql.ENUM('MERCHANDISER', name='staffrole').create(op.get_bind(), checkfirst=True)
    op.create_table(
        'store_members',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('store_id', sa.Uuid(), nullable=False),
        sa.Column('firebase_uid', sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column('email', sqlmodel.sql.sqltypes.AutoString(length=254), nullable=False),
        sa.Column('role', ROLE, nullable=False),
        sa.Column('added_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['store_id'], ['stores.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_store_members_store_id'), 'store_members', ['store_id'], unique=False)
    op.create_index(op.f('ix_store_members_firebase_uid'), 'store_members', ['firebase_uid'], unique=True)
    op.create_table(
        'store_invites',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('store_id', sa.Uuid(), nullable=False),
        sa.Column('email', sqlmodel.sql.sqltypes.AutoString(length=254), nullable=False),
        sa.Column('role', ROLE, nullable=False),
        sa.Column('token_hash', sqlmodel.sql.sqltypes.AutoString(length=64), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('accepted_at', sa.DateTime(), nullable=True),
        sa.Column('cancelled_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['store_id'], ['stores.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_store_invites_store_id'), 'store_invites', ['store_id'], unique=False)
    op.create_index(op.f('ix_store_invites_token_hash'), 'store_invites', ['token_hash'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_store_invites_token_hash'), table_name='store_invites')
    op.drop_index(op.f('ix_store_invites_store_id'), table_name='store_invites')
    op.drop_table('store_invites')
    op.drop_index(op.f('ix_store_members_firebase_uid'), table_name='store_members')
    op.drop_index(op.f('ix_store_members_store_id'), table_name='store_members')
    op.drop_table('store_members')
    if op.get_bind().dialect.name == 'postgresql':
        postgresql.ENUM(name='staffrole').drop(op.get_bind(), checkfirst=True)
