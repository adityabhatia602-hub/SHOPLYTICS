"""allow null sale item unit cost

Revision ID: 7c1e5a9b2d10
Revises: 4ba932094336
Create Date: 2026-12-31 12:00:00.000000

A NULL unit_cost means the historical cost was not available when the sale was
recorded. A unit_cost of 0 stays a valid, recorded zero cost.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c1e5a9b2d10'
down_revision: Union[str, None] = '4ba932094336'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        'sales_items',
        'unit_cost',
        existing_type=sa.Numeric(precision=12, scale=2),
        nullable=True,
    )


def downgrade() -> None:
    # Fails when NULL unit_cost rows exist, because the old schema could not
    # store a missing cost.
    op.alter_column(
        'sales_items',
        'unit_cost',
        existing_type=sa.Numeric(precision=12, scale=2),
        nullable=False,
    )
