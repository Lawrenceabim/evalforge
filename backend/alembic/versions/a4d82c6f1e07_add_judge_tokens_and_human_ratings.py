"""add judge tokens and human ratings

Revision ID: a4d82c6f1e07
Revises: 7c1e5a90b3d2
Create Date: 2026-12-28 17:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a4d82c6f1e07"
down_revision: str | Sequence[str] | None = "7c1e5a90b3d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema. Only adds empty columns, so existing runs are untouched."""
    op.add_column("run_results", sa.Column("judge_input_tokens", sa.Integer(), nullable=True))
    op.add_column("run_results", sa.Column("judge_output_tokens", sa.Integer(), nullable=True))
    op.add_column("run_results", sa.Column("human_passed", sa.Boolean(), nullable=True))
    op.add_column("run_results", sa.Column("human_note", sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema. Deletes every human rating."""
    op.drop_column("run_results", "human_note")
    op.drop_column("run_results", "human_passed")
    op.drop_column("run_results", "judge_output_tokens")
    op.drop_column("run_results", "judge_input_tokens")
