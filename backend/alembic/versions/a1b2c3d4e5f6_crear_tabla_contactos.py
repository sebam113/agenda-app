"""crear tabla contactos

Revision ID: a1b2c3d4e5f6
Revises: 
Create Date: 2026-12-21 14:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('contactos',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=150), nullable=False),
        sa.Column('telefono', sa.String(length=30), nullable=True),
        sa.Column('nota', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_contactos_id'), 'contactos', ['id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_contactos_id'), table_name='contactos')
    op.drop_table('contactos')
