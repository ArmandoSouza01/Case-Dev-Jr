"""add_unique_constraint_prices_symbol_date

Revision ID: 82bc5cef7d04
Revises: 002
Create Date: 2025-09-24 21:19:48.393538

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '82bc5cef7d04'
down_revision: Union[str, None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add unique constraint on (symbol_id, date) for prices table."""
    # Add unique constraint for ON CONFLICT functionality
    op.create_unique_constraint(
        'uq_prices_symbol_date',
        'prices',
        ['symbol_id', 'date']
    )


def downgrade() -> None:
    """Remove unique constraint on (symbol_id, date) for prices table."""
    op.drop_constraint('uq_prices_symbol_date', 'prices', type_='unique')
