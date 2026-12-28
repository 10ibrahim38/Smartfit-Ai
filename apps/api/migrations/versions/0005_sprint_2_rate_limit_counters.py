"""sprint 2: rate limit counters (NFR-05)

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-21 20:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'rate_limit_counters',
        sa.Column('bucket', sqlmodel.sql.sqltypes.AutoString(length=120), nullable=False),
        sa.Column('window_start', sa.DateTime(), nullable=False),
        sa.Column('count', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('bucket', 'window_start'),
    )


def downgrade() -> None:
    op.drop_table('rate_limit_counters')
