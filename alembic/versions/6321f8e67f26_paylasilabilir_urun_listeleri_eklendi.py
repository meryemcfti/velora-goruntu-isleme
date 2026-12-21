from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '6321f8e67f26'
down_revision: Union[str, Sequence[str], None] = '61b762ac2615'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table('urun_listeleri',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('liste_adi', sa.String(length=150), nullable=False),
    sa.Column('aciklama', sa.Text(), nullable=True),
    sa.Column('paylasim_anahtari', sa.String(length=100), nullable=True),
    sa.Column('paylasim_aktif', sa.Boolean(), nullable=False),
    sa.Column('olusturulma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_urun_listeleri_kullanici_id'), 'urun_listeleri', ['kullanici_id'], unique=False)
    op.create_index(op.f('ix_urun_listeleri_paylasim_anahtari'), 'urun_listeleri', ['paylasim_anahtari'], unique=True)
    op.create_table('urun_liste_adimlari',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('liste_id', sa.Integer(), nullable=False),
    sa.Column('urun_id', sa.Integer(), nullable=False),
    sa.Column('eklenme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['liste_id'], ['urun_listeleri.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['urun_id'], ['urunler.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('liste_id', 'urun_id')
    )
    op.create_index(op.f('ix_urun_liste_adimlari_liste_id'), 'urun_liste_adimlari', ['liste_id'], unique=False)


def downgrade() -> None:

    op.drop_index(op.f('ix_urun_liste_adimlari_liste_id'), table_name='urun_liste_adimlari')
    op.drop_table('urun_liste_adimlari')
    op.drop_index(op.f('ix_urun_listeleri_paylasim_anahtari'), table_name='urun_listeleri')
    op.drop_index(op.f('ix_urun_listeleri_kullanici_id'), table_name='urun_listeleri')
    op.drop_table('urun_listeleri')
