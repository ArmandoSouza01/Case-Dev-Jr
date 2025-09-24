"""Add missing columns to metrics table

Revision ID: 003
Revises: 002
Create Date: 2025-09-24 18:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add missing columns to metrics table
    op.add_column('metrics', sa.Column('total_trades', sa.Integer(), nullable=True, default=0, comment='Total number of trades'))
    op.add_column('metrics', sa.Column('winning_trades', sa.Integer(), nullable=True, default=0, comment='Number of winning trades'))
    op.add_column('metrics', sa.Column('losing_trades', sa.Integer(), nullable=True, default=0, comment='Number of losing trades'))


def downgrade() -> None:
    # Remove added columns from metrics table
    op.drop_column('metrics', 'losing_trades')
    op.drop_column('metrics', 'winning_trades')
    op.drop_column('metrics', 'total_trades')