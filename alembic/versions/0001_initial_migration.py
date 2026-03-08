"""initial migration - create users and todos tables

Revision ID: 0001
Revises: 
Create Date: 2026-03-07 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id",         sa.Integer(),  primary_key=True, index=True),
        sa.Column("email",      sa.String(),   nullable=False, unique=True, index=True),
        sa.Column("username",   sa.String(),   nullable=False, unique=True, index=True),
        sa.Column("hashed_pw",  sa.String(),   nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "todos",
        sa.Column("id",          sa.Integer(), primary_key=True, index=True),
        sa.Column("title",       sa.String(),  nullable=False),
        sa.Column("description", sa.String(),  nullable=True),
        sa.Column("completed",   sa.Boolean(), nullable=True),
        sa.Column("created_at",  sa.DateTime(), nullable=True),
        sa.Column(
            "owner_id",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("todos")
    op.drop_table("users")