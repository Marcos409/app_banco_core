"""make_asesor_id_nullable

Revision ID: cd1a8d150a6e
Revises: 646ba538d218
Create Date: 2026-06-19 15:56:53.059522

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cd1a8d150a6e'
down_revision: Union[str, None] = '646ba538d218'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("solicitudes_credito", "asesor_id", nullable=True)


def downgrade() -> None:
    op.alter_column("solicitudes_credito", "asesor_id", nullable=False)
