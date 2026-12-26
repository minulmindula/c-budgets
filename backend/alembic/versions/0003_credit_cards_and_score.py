"""Add credit_limit column to accounts for UK credit card tracking.

Revision ID: 0003_credit_cards_and_score
Revises: 0002_categories_and_salary_rules
Create Date: 2026-12-26
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_credit_cards_and_score"
down_revision = "0002_categories_and_salary_rules"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "accounts",
        sa.Column("credit_limit", sa.Numeric(precision=14, scale=2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("accounts", "credit_limit")
