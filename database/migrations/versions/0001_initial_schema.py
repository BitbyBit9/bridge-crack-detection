"""Initial normalized bridge inspection schema

Revision ID: 0001
Revises:
Create Date: 2026-12-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Base.metadata tables are created via SQLAlchemy ORM models
    pass


def downgrade() -> None:
    pass
