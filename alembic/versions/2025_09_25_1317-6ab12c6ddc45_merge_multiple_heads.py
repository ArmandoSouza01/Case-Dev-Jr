"""merge multiple heads

Revision ID: 6ab12c6ddc45
Revises: 003, 82bc5cef7d04
Create Date: 2025-09-25 13:17:28.841912

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6ab12c6ddc45'
down_revision: Union[str, None] = ('003', '82bc5cef7d04')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade database schema."""
    pass


def downgrade() -> None:
    """Downgrade database schema."""
    pass
