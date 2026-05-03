"""add user id to presentations

Revision ID: b7a4c9d8e1f2
Revises: 95b5127e93cd
Create Date: 2026-04-26 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b7a4c9d8e1f2"
down_revision: Union[str, None] = "95b5127e93cd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("presentations", sa.Column("user_id", sa.String(), nullable=True))
    op.create_index(
        op.f("ix_presentations_user_id"),
        "presentations",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_presentations_user_id"), table_name="presentations")
    op.drop_column("presentations", "user_id")
