"""Add error_message field to backtests table

Revision ID: 002
Revises: 001
Create Date: 2025-09-24 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add error_message column to backtests table
    op.add_column('backtests', sa.Column('error_message', sa.Text(), nullable=True, comment='Error message if backtest failed'))


def downgrade() -> None:
    # Remove error_message column from backtests table
    op.drop_column('backtests', 'error_message')