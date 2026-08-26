"""rename storage path to storage key

Revision ID: 328fa394133c
Revises: ea1c60cdcb34
Create Date: 2026-08-26 11:33:07.510286

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '328fa394133c'
down_revision: Union[str, Sequence[str], None] = 'ea1c60cdcb34'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema."""

    op.alter_column(
        "documents",
        "storage_path",
        new_column_name="storage_key",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.alter_column(
        "documents",
        "storage_key",
        new_column_name="storage_path",
    )