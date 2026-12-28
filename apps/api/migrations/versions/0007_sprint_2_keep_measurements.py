"""sprint 2: keep a result's error ranges and photo note so it can be re-matched later in the visit (WG-06)

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-22 10:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0007'
down_revision: Union[str, None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ERRORS = ('chest_err_cm', 'waist_err_cm', 'hip_err_cm', 'shoulder_err_cm')


def upgrade() -> None:
    with op.batch_alter_table('size_recommendations') as t:
        for name in ERRORS:
            t.add_column(sa.Column(name, sa.Float(), nullable=True))
        t.add_column(sa.Column('outside_training_range', sa.Boolean(), nullable=False, server_default=sa.false()))
        t.add_column(sa.Column('photo_note', sqlmodel.sql.sqltypes.AutoString(length=400), nullable=True))
        t.add_column(sa.Column('photo_note_code', sqlmodel.sql.sqltypes.AutoString(length=40), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('size_recommendations') as t:
        for name in ('photo_note_code', 'photo_note', 'outside_training_range', *reversed(ERRORS)):
            t.drop_column(name)
