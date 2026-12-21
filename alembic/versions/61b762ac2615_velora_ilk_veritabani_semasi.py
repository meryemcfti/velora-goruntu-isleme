from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '61b762ac2615'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table('kullanicilar',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('ad', sa.String(length=100), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('sifre_hash', sa.String(length=255), nullable=False),
    sa.Column('aktif', sa.Boolean(), nullable=False),
    sa.Column('olusturulma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_kullanicilar_email'), 'kullanicilar', ['email'], unique=True)
    op.create_table('urunler',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('urun_adi', sa.String(length=255), nullable=False),
    sa.Column('marka', sa.String(length=150), nullable=True),
    sa.Column('kategori', sa.String(length=100), nullable=True),
    sa.Column('barkod', sa.String(length=50), nullable=True),
    sa.Column('icerikler', sa.Text(), nullable=True),
    sa.Column('olusturulma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_urunler_barkod'), 'urunler', ['barkod'], unique=True)
    op.create_table('bakim_rutinleri',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('rutin_adi', sa.String(length=100), nullable=False),
    sa.Column('rutin_tipi', sa.String(length=20), nullable=False),
    sa.Column('aktif', sa.Boolean(), nullable=False),
    sa.Column('olusturulma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("rutin_tipi IN ('sabah', 'aksam')", name='ck_rutin_tipi'),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bakim_rutinleri_kullanici_id'), 'bakim_rutinleri', ['kullanici_id'], unique=False)
    op.create_table('cilt_analizleri',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('basarili', sa.Boolean(), nullable=False),
    sa.Column('kalite_sonucu', sa.JSON(), nullable=True),
    sa.Column('gorunum_sonucu', sa.JSON(), nullable=True),
    sa.Column('model_surumu', sa.String(length=50), nullable=True),
    sa.Column('analiz_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_cilt_analizleri_kullanici_id'), 'cilt_analizleri', ['kullanici_id'], unique=False)
    op.create_table('cilt_profilleri',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('cilt_tipi', sa.String(length=50), nullable=True),
    sa.Column('hassasiyet', sa.String(length=50), nullable=True),
    sa.Column('cilt_hedefleri', sa.JSON(), nullable=True),
    sa.Column('notlar', sa.Text(), nullable=True),
    sa.Column('guncellenme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kullanici_id')
    )
    op.create_table('demo_odemeler',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('islem_no', sa.String(length=100), nullable=False),
    sa.Column('tutar', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('para_birimi', sa.String(length=3), nullable=False),
    sa.Column('durum', sa.String(length=20), nullable=False),
    sa.Column('odeme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("durum IN ('bekliyor', 'basarili', 'basarisiz', 'iptal')", name='ck_odeme_durum'),
    sa.CheckConstraint('tutar >= 0', name='ck_odeme_tutar'),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('islem_no')
    )
    op.create_index(op.f('ix_demo_odemeler_kullanici_id'), 'demo_odemeler', ['kullanici_id'], unique=False)
    op.create_table('kisisel_filtreler',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('icerik_adi', sa.String(length=255), nullable=False),
    sa.Column('aciklama', sa.Text(), nullable=True),
    sa.Column('olusturulma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kullanici_id', 'icerik_adi')
    )
    op.create_index(op.f('ix_kisisel_filtreler_kullanici_id'), 'kisisel_filtreler', ['kullanici_id'], unique=False)
    op.create_table('kozmetik_analizleri',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('urun_id', sa.Integer(), nullable=True),
    sa.Column('icerik_metni', sa.Text(), nullable=False),
    sa.Column('analiz_sonucu', sa.JSON(), nullable=False),
    sa.Column('uygulanan_filtreler', sa.JSON(), nullable=True),
    sa.Column('kullanici_onayi', sa.Boolean(), nullable=False),
    sa.Column('analiz_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['urun_id'], ['urunler.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_kozmetik_analizleri_kullanici_id'), 'kozmetik_analizleri', ['kullanici_id'], unique=False)
    op.create_table('kullanici_urunleri',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('urun_id', sa.Integer(), nullable=False),
    sa.Column('favori', sa.Boolean(), nullable=False),
    sa.Column('notlar', sa.Text(), nullable=True),
    sa.Column('eklenme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['urun_id'], ['urunler.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kullanici_id', 'urun_id')
    )
    op.create_index(op.f('ix_kullanici_urunleri_kullanici_id'), 'kullanici_urunleri', ['kullanici_id'], unique=False)
    op.create_table('kullanim_kayitlari',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('islem_tipi', sa.String(length=50), nullable=False),
    sa.Column('islem_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("islem_tipi IN ('cilt_analizi', 'kozmetik_analizi')", name='ck_kullanim_islem'),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_kullanim_kayitlari_islem_tarihi'), 'kullanim_kayitlari', ['islem_tarihi'], unique=False)
    op.create_index(op.f('ix_kullanim_kayitlari_kullanici_id'), 'kullanim_kayitlari', ['kullanici_id'], unique=False)
    op.create_table('uyelikler',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('paket', sa.String(length=20), nullable=False),
    sa.Column('durum', sa.String(length=20), nullable=False),
    sa.Column('baslangic_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('bitis_tarihi', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("durum IN ('aktif', 'iptal', 'sona_erdi')", name='ck_uyelik_durum'),
    sa.CheckConstraint("paket IN ('free', 'premium')", name='ck_uyelik_paket'),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kullanici_id')
    )
    op.create_table('hatirlatmalar',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('rutin_id', sa.Integer(), nullable=False),
    sa.Column('baslik', sa.String(length=150), nullable=False),
    sa.Column('saat', sa.Integer(), nullable=False),
    sa.Column('dakika', sa.Integer(), nullable=False),
    sa.Column('aktif', sa.Boolean(), nullable=False),
    sa.CheckConstraint('dakika BETWEEN 0 AND 59', name='ck_hatirlatma_dakika'),
    sa.CheckConstraint('saat BETWEEN 0 AND 23', name='ck_hatirlatma_saat'),
    sa.ForeignKeyConstraint(['rutin_id'], ['bakim_rutinleri.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_hatirlatmalar_rutin_id'), 'hatirlatmalar', ['rutin_id'], unique=False)
    op.create_table('rutin_adimlari',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('rutin_id', sa.Integer(), nullable=False),
    sa.Column('urun_id', sa.Integer(), nullable=True),
    sa.Column('adim_adi', sa.String(length=150), nullable=False),
    sa.Column('sira', sa.Integer(), nullable=False),
    sa.Column('aciklama', sa.Text(), nullable=True),
    sa.CheckConstraint('sira > 0', name='ck_adim_sirasi'),
    sa.ForeignKeyConstraint(['rutin_id'], ['bakim_rutinleri.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['urun_id'], ['urunler.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('rutin_id', 'sira')
    )
    op.create_index(op.f('ix_rutin_adimlari_rutin_id'), 'rutin_adimlari', ['rutin_id'], unique=False)


def downgrade() -> None:

    op.drop_index(op.f('ix_rutin_adimlari_rutin_id'), table_name='rutin_adimlari')
    op.drop_table('rutin_adimlari')
    op.drop_index(op.f('ix_hatirlatmalar_rutin_id'), table_name='hatirlatmalar')
    op.drop_table('hatirlatmalar')
    op.drop_table('uyelikler')
    op.drop_index(op.f('ix_kullanim_kayitlari_kullanici_id'), table_name='kullanim_kayitlari')
    op.drop_index(op.f('ix_kullanim_kayitlari_islem_tarihi'), table_name='kullanim_kayitlari')
    op.drop_table('kullanim_kayitlari')
    op.drop_index(op.f('ix_kullanici_urunleri_kullanici_id'), table_name='kullanici_urunleri')
    op.drop_table('kullanici_urunleri')
    op.drop_index(op.f('ix_kozmetik_analizleri_kullanici_id'), table_name='kozmetik_analizleri')
    op.drop_table('kozmetik_analizleri')
    op.drop_index(op.f('ix_kisisel_filtreler_kullanici_id'), table_name='kisisel_filtreler')
    op.drop_table('kisisel_filtreler')
    op.drop_index(op.f('ix_demo_odemeler_kullanici_id'), table_name='demo_odemeler')
    op.drop_table('demo_odemeler')
    op.drop_table('cilt_profilleri')
    op.drop_index(op.f('ix_cilt_analizleri_kullanici_id'), table_name='cilt_analizleri')
    op.drop_table('cilt_analizleri')
    op.drop_index(op.f('ix_bakim_rutinleri_kullanici_id'), table_name='bakim_rutinleri')
    op.drop_table('bakim_rutinleri')
    op.drop_index(op.f('ix_urunler_barkod'), table_name='urunler')
    op.drop_table('urunler')
    op.drop_index(op.f('ix_kullanicilar_email'), table_name='kullanicilar')
    op.drop_table('kullanicilar')
