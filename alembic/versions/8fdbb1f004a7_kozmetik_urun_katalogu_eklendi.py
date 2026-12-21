from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '8fdbb1f004a7'
down_revision: Union[str, Sequence[str], None] = 'eadfb7785a9b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table('kozmetik_katalogu',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('barkod', sa.String(length=50), nullable=False),
    sa.Column('urun_adi', sa.String(length=255), nullable=False),
    sa.Column('marka', sa.String(length=150), nullable=True),
    sa.Column('kategori', sa.String(length=100), nullable=True),
    sa.Column('kategoriler', sa.JSON(), nullable=True),
    sa.Column('icerikler', sa.Text(), nullable=False),
    sa.Column('kaynak', sa.String(length=100), nullable=False),
    sa.Column('kaynak_url', sa.Text(), nullable=True),
    sa.Column('guncellenme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_kozmetik_katalogu_barkod'), 'kozmetik_katalogu', ['barkod'], unique=True)


def downgrade() -> None:

    op.drop_index(op.f('ix_kozmetik_katalogu_barkod'), table_name='kozmetik_katalogu')
    op.drop_table('kozmetik_katalogu')
