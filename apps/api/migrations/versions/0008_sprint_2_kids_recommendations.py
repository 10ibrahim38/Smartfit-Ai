"""sprint 2: kids' sizes shown, counted without any of the child's details (WG-07)

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-22 14:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'kids_recommendations',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('store_id', sa.Uuid(), nullable=False),
        sa.Column('consent_id', sa.Uuid(), nullable=False),
        sa.Column('chart_id', sa.Uuid(), nullable=True),
        sa.Column('chart_name', sqlmodel.sql.sqltypes.AutoString(length=120), nullable=True),
        sa.Column('size_label', sqlmodel.sql.sqltypes.AutoString(length=20), nullable=True),
        sa.Column('confidence', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['consent_id'], ['consent_records.id']),
        sa.ForeignKeyConstraint(['store_id'], ['stores.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_kids_recommendations_store_id'), 'kids_recommendations', ['store_id'])
    op.create_index(op.f('ix_kids_recommendations_consent_id'), 'kids_recommendations', ['consent_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_kids_recommendations_consent_id'), table_name='kids_recommendations')
    op.drop_index(op.f('ix_kids_recommendations_store_id'), table_name='kids_recommendations')
    op.drop_table('kids_recommendations')
