
from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    Integer,
    Boolean,
    DateTime,
    Date,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Numeric,
    JSON,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class Kullanici(Base):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True
    )
    sifre_hash: Mapped[str] = mapped_column(String(255))
    aktif: Mapped[bool] = mapped_column(
        Boolean, default=True
    )
    olusturulma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class CiltProfili(Base):
    __tablename__ = "cilt_profilleri"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        unique=True
    )
    cilt_tipi: Mapped[str | None] = mapped_column(String(50))
    hassasiyet: Mapped[str | None] = mapped_column(String(50))
    cilt_hedefleri: Mapped[list | None] = mapped_column(JSON)
    notlar: Mapped[str | None] = mapped_column(Text)
    guncellenme_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )


class KisiselFiltre(Base):
    __tablename__ = "kisisel_filtreler"
    __table_args__ = (
        UniqueConstraint("kullanici_id", "icerik_adi"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )
    icerik_adi: Mapped[str] = mapped_column(String(255))
    aciklama: Mapped[str | None] = mapped_column(Text)
    olusturulma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Urun(Base):
    __tablename__ = "urunler"

    id: Mapped[int] = mapped_column(primary_key=True)
    urun_adi: Mapped[str] = mapped_column(String(255))
    marka: Mapped[str | None] = mapped_column(String(150))
    kategori: Mapped[str | None] = mapped_column(String(100))
    barkod: Mapped[str | None] = mapped_column(
        String(50), unique=True, index=True
    )
    icerikler: Mapped[str | None] = mapped_column(Text)
    olusturulma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class KullaniciUrunu(Base):
    __tablename__ = "kullanici_urunleri"
    __table_args__ = (
        UniqueConstraint("kullanici_id", "urun_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )
    urun_id: Mapped[int] = mapped_column(
        ForeignKey("urunler.id", ondelete="CASCADE")
    )
    favori: Mapped[bool] = mapped_column(Boolean, default=False)
    notlar: Mapped[str | None] = mapped_column(Text)
    eklenme_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class CiltAnalizi(Base):
    __tablename__ = "cilt_analizleri"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )
    basarili: Mapped[bool] = mapped_column(Boolean)
    kalite_sonucu: Mapped[dict | None] = mapped_column(JSON)
    gorunum_sonucu: Mapped[dict | None] = mapped_column(JSON)
    model_surumu: Mapped[str | None] = mapped_column(String(50))
    analiz_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class KozmetikAnalizi(Base):
    __tablename__ = "kozmetik_analizleri"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )
    urun_id: Mapped[int | None] = mapped_column(
        ForeignKey("urunler.id", ondelete="SET NULL")
    )
    icerik_metni: Mapped[str] = mapped_column(Text)
    analiz_sonucu: Mapped[dict] = mapped_column(JSON)
    uygulanan_filtreler: Mapped[list | None] = mapped_column(JSON)
    kullanici_onayi: Mapped[bool] = mapped_column(
        Boolean, default=False
    )
    analiz_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class BakimRutini(Base):
    __tablename__ = "bakim_rutinleri"
    __table_args__ = (
        CheckConstraint(
            "rutin_tipi IN ('sabah', 'aksam')",
            name="ck_rutin_tipi"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )
    rutin_adi: Mapped[str] = mapped_column(String(100))
    rutin_tipi: Mapped[str] = mapped_column(String(20))
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    olusturulma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class RutinAdimi(Base):
    __tablename__ = "rutin_adimlari"
    __table_args__ = (
        UniqueConstraint("rutin_id", "sira"),
        CheckConstraint("sira > 0", name="ck_adim_sirasi"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    rutin_id: Mapped[int] = mapped_column(
        ForeignKey("bakim_rutinleri.id", ondelete="CASCADE"),
        index=True
    )
    urun_id: Mapped[int | None] = mapped_column(
        ForeignKey("urunler.id", ondelete="SET NULL")
    )
    adim_adi: Mapped[str] = mapped_column(String(150))
    sira: Mapped[int] = mapped_column(Integer)
    aciklama: Mapped[str | None] = mapped_column(Text)


class Hatirlatma(Base):
    __tablename__ = "hatirlatmalar"
    __table_args__ = (
        CheckConstraint(
            "saat BETWEEN 0 AND 23",
            name="ck_hatirlatma_saat"
        ),
        CheckConstraint(
            "dakika BETWEEN 0 AND 59",
            name="ck_hatirlatma_dakika"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    rutin_id: Mapped[int] = mapped_column(
        ForeignKey("bakim_rutinleri.id", ondelete="CASCADE"),
        index=True
    )
    baslik: Mapped[str] = mapped_column(String(150))
    saat: Mapped[int] = mapped_column(Integer)
    dakika: Mapped[int] = mapped_column(Integer)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)


class Uyelik(Base):
    __tablename__ = "uyelikler"
    __table_args__ = (
        CheckConstraint(
            "paket IN ('free', 'premium')",
            name="ck_uyelik_paket"
        ),
        CheckConstraint(
            "durum IN ('aktif', 'iptal', 'sona_erdi')",
            name="ck_uyelik_durum"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        unique=True
    )
    paket: Mapped[str] = mapped_column(
        String(20), default="free"
    )
    durum: Mapped[str] = mapped_column(
        String(20), default="aktif"
    )
    baslangic_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    bitis_tarihi: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )


class KullanimKaydi(Base):
    __tablename__ = "kullanim_kayitlari"
    __table_args__ = (
        CheckConstraint(
            "islem_tipi IN ('cilt_analizi', 'kozmetik_analizi')",
            name="ck_kullanim_islem"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )
    islem_tipi: Mapped[str] = mapped_column(String(50))
    islem_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True
    )


class DemoOdeme(Base):
    __tablename__ = "demo_odemeler"
    __table_args__ = (
        CheckConstraint(
            "tutar >= 0", name="ck_odeme_tutar"
        ),
        CheckConstraint(
            "durum IN ('bekliyor', 'basarili', 'basarisiz', 'iptal')",
            name="ck_odeme_durum"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )
    islem_no: Mapped[str] = mapped_column(
        String(100), unique=True
    )
    tutar: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    para_birimi: Mapped[str] = mapped_column(
        String(3), default="TRY"
    )
    durum: Mapped[str] = mapped_column(
        String(20), default="bekliyor"
    )
    odeme_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UrunListesi(Base):
    __tablename__ = "urun_listeleri"

    id: Mapped[int] = mapped_column(primary_key=True)

    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"),
        index=True
    )

    liste_adi: Mapped[str] = mapped_column(String(150))

    aciklama: Mapped[str | None] = mapped_column(Text)

    paylasim_anahtari: Mapped[str | None] = mapped_column(
        String(100), unique=True, index=True
    )

    paylasim_aktif: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    olusturulma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UrunListeAdimi(Base):
    __tablename__ = "urun_liste_adimlari"

    __table_args__ = (
        UniqueConstraint("liste_id", "urun_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    liste_id: Mapped[int] = mapped_column(
        ForeignKey("urun_listeleri.id", ondelete="CASCADE"),
        index=True
    )

    urun_id: Mapped[int] = mapped_column(
        ForeignKey("urunler.id", ondelete="CASCADE")
    )

    eklenme_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class BakimTamamlanmaKaydi(Base):

    __tablename__ = "bakim_tamamlanma_kayitlari"

    __table_args__ = (
        UniqueConstraint(
            "rutin_id", "bakim_tarihi",
            name="uq_rutin_bakim_tarihi"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    rutin_id: Mapped[int] = mapped_column(
        ForeignKey("bakim_rutinleri.id", ondelete="CASCADE"),
        index=True
    )

    bakim_tarihi: Mapped[date] = mapped_column(
        Date, index=True
    )

    tamamlandi: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    tamamlanma_zamani: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class KozmetikKatalogu(Base):
    __tablename__ = "kozmetik_katalogu"

    id: Mapped[int] = mapped_column(primary_key=True)

    barkod: Mapped[str] = mapped_column(
        String(50), unique=True, index=True
    )

    urun_adi: Mapped[str] = mapped_column(String(255))
    marka: Mapped[str | None] = mapped_column(String(150))
    kategori: Mapped[str | None] = mapped_column(String(100))
    kategoriler: Mapped[list | None] = mapped_column(JSON)
    icerikler: Mapped[str] = mapped_column(Text)

    kaynak: Mapped[str] = mapped_column(String(100))
    kaynak_url: Mapped[str | None] = mapped_column(Text)

    guncellenme_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
