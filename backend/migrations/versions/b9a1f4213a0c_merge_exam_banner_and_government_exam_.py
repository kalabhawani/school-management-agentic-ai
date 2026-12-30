"""merge exam banner and government exam updates heads

Revision ID: b9a1f4213a0c
Revises: f5a2c9d7b103, c8d1e5f7a902
Create Date: 2026-12-29 18:43:28.347533

"""
from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = 'b9a1f4213a0c'
down_revision: str | Sequence[str] | None = ('f5a2c9d7b103', 'c8d1e5f7a902')
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
