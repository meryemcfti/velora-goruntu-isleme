from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'eadfb7785a9b'
down_revision: Union[str, Sequence[str], None] = '6321f8e67f26'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table('bakim_tamamlanma_kayitlari',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('rutin_id', sa.Integer(), nullable=False),
    sa.Column('bakim_tarihi', sa.Date(), nullable=False),
    sa.Column('tamamlandi', sa.Boolean(), nullable=False),
    sa.Column('tamamlanma_zamani', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['rutin_id'], ['bakim_rutinleri.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('rutin_id', 'bakim_tarihi', name='uq_rutin_bakim_tarihi')
    )
    op.create_index(op.f('ix_bakim_tamamlanma_kayitlari_bakim_tarihi'), 'bakim_tamamlanma_kayitlari', ['bakim_tarihi'], unique=False)
    op.create_index(op.f('ix_bakim_tamamlanma_kayitlari_rutin_id'), 'bakim_tamamlanma_kayitlari', ['rutin_id'], unique=False)


def downgrade() -> None:

    op.drop_index(op.f('ix_bakim_tamamlanma_kayitlari_rutin_id'), table_name='bakim_tamamlanma_kayitlari')
    op.drop_index(op.f('ix_bakim_tamamlanma_kayitlari_bakim_tarihi'), table_name='bakim_tamamlanma_kayitlari')
    op.drop_table('bakim_tamamlanma_kayitlari')
