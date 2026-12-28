"""allow documind as a provider

Revision ID: 7c1e5a90b3d2
Revises: 2b0fe85e1d4b
Create Date: 2026-12-28 16:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7c1e5a90b3d2"
down_revision: str | Sequence[str] | None = "2b0fe85e1d4b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = ("provider_keys", "runs")


def _replace_check(condition: str) -> None:
    for table in TABLES:
        name = op.f(f"ck_{table}_provider_known")
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, condition)


def upgrade() -> None:
    """Upgrade schema."""
    _replace_check("provider IN ('openai', 'anthropic', 'documind')")


def downgrade() -> None:
    """Downgrade schema. Fails, and changes nothing, while DocuMind keys or runs exist."""
    _replace_check("provider IN ('openai', 'anthropic')")
