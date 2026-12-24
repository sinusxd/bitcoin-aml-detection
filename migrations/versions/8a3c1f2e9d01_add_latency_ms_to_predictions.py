"""add latency_ms to predictions

Revision ID: 8a3c1f2e9d01
Revises: 5f9985b35242
Create Date: 2026-12-23 23:45:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8a3c1f2e9d01"
down_revision: str | Sequence[str] | None = "5f9985b35242"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "predictions",
        sa.Column("latency_ms", sa.Float(), server_default="0.0", nullable=False),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("predictions", "latency_ms")
