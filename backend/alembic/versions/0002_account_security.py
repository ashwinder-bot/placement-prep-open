"""recovery codes and two-step sign-in

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('recovery_hash', sa.String(length=64), nullable=True))
    op.add_column('users', sa.Column('totp_secret', sa.String(length=40), nullable=True))
    op.add_column('users', sa.Column('totp_enabled', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('users', sa.Column('totp_last_step', sa.Integer(), nullable=False, server_default='0'))


def downgrade() -> None:
    for column in ('totp_last_step', 'totp_enabled', 'totp_secret', 'recovery_hash'):
        op.drop_column('users', column)
