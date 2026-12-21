"""crear usuarios y usuario_id en contactos

Revision ID: 379e993e3b49
Revises: 
Create Date: 2026-12-17 16:50:42.443547

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '379e993e3b49'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('usuarios',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=150), nullable=False),
        sa.Column('password_hash', sa.String(), nullable=True),
        sa.Column('google_id', sa.String(), nullable=True),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('google_id')
    )
    op.create_index(op.f('ix_usuarios_email'), 'usuarios', ['email'], unique=True)
    op.create_index(op.f('ix_usuarios_id'), 'usuarios', ['id'], unique=False)

    # Los contactos actuales son de prueba: se borran antes de exigir usuario_id
    op.execute("DELETE FROM contactos")

    op.add_column('contactos', sa.Column('usuario_id', sa.Integer(), nullable=False))
    op.create_index(op.f('ix_contactos_usuario_id'), 'contactos', ['usuario_id'], unique=False)
    op.create_foreign_key(
        'contactos_usuario_id_fkey', 'contactos', 'usuarios',
        ['usuario_id'], ['id'], ondelete='CASCADE'
    )


def downgrade() -> None:
    op.drop_constraint('contactos_usuario_id_fkey', 'contactos', type_='foreignkey')
    op.drop_index(op.f('ix_contactos_usuario_id'), table_name='contactos')
    op.drop_column('contactos', 'usuario_id')
    op.drop_index(op.f('ix_usuarios_id'), table_name='usuarios')
    op.drop_index(op.f('ix_usuarios_email'), table_name='usuarios')
    op.drop_table('usuarios')
