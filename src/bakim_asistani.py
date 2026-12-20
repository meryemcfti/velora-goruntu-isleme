from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database import get_db
from src.auth import aktif_kullanici
from src.models import Kullanici, CiltProfili, KisiselFiltre, CiltAnalizi
from src.gorsel_bakim import gorsel_oneri_olustur

router = APIRouter(
    prefix="/bakim",
    tags=["Bakim Asistani"]
)

TIP_ONERILERI = {
    "Normal": "Basit ve dengeli bir bakım rutini tercih edin.",
    "Kuru": "Nazik temizleyici ve yoğun nemlendirici tercih edin.",
    "Yağlı": "Hafif yapılı nemlendirici ve nazik temizleyici tercih edin.",
    "Karma": "Farklı yüz bölgelerinin nem ihtiyacına göre bakım uygulayın."
}

HEDEF_ONERILERI = {
    "Nemlendirme": "Düzenli nemlendirmeye öncelik verin.",
    "Akne görünümü": "Gözenekleri tıkamayan ürünleri tercih edin. Kalıcı aknede dermatoloğa danışın.",
    "Leke görünümü": "Düzenli güneş korumasına öncelik verin.",
    "Gözenek görünümü": "Sert peeling ve aşırı temizlemeden kaçının.",
    "Yağ dengesi": "Cildi aşırı kurutmadan düzenli temizleyin.",
    "İnce çizgi görünümü": "Nemlendirme ve güneş korumasına öncelik verin."
}


def bakim_onerisi_olustur(
    cilt_tipi=None,
    hassasiyet=None,
    hedefler=None,
    filtreler=None,
    gorunum=None,
    analiz_id=None,
    analiz_tarihi=None
):
    hedefler = list(dict.fromkeys(hedefler or []))
    filtreler = list(dict.fromkeys(filtreler or []))

    profil_tamamlandi = (
        cilt_tipi in TIP_ONERILERI
        and hassasiyet in ("Düşük", "Orta", "Yüksek")
    )

    temizleyici = "Nazik yüz temizleyici"
    nemlendirici = "Cildinize uygun nemlendirici"

    if cilt_tipi == "Kuru":
        nemlendirici = "Yoğun nemlendirici"
    elif cilt_tipi == "Yağlı":
        nemlendirici = "Hafif yapılı nemlendirici"
    elif cilt_tipi == "Karma":
        nemlendirici = "Bölgesel ihtiyaca uygun nemlendirici"

    sabah = [
        temizleyici,
        nemlendirici,
        "Geniş spektrumlu SPF 30+ güneş koruyucu"
    ]

    aksam = [
        temizleyici,
        nemlendirici
    ]

    oneriler = [
        TIP_ONERILERI.get(
            cilt_tipi,
            "Cilt tipinizi belirleyene kadar temel ve nazik bakım uygulayın."
        )
    ]

    if hassasiyet == "Yüksek":
        oneriler.append(
            "Parfümsüz ürünleri tercih edin ve yeni ürünleri küçük bir bölgede deneyin."
        )
        oneriler.append(
            "Sert peeling ve tahriş edici uygulamalardan kaçının."
        )
    elif hassasiyet == "Orta":
        oneriler.append(
            "Yeni ürünleri rutininize tek tek ekleyin."
        )
    elif hassasiyet == "Düşük":
        oneriler.append(
            "Düşük hassasiyet tahriş riskinin olmadığı anlamına gelmez."
        )
    else:
        oneriler.append(
            "Hassasiyet durumunuzu profilinizden belirleyebilirsiniz."
        )

    hedef_onerileri = [
        {
            "hedef": hedef,
            "oneri": HEDEF_ONERILERI[hedef]
        }
        for hedef in hedefler
        if hedef in HEDEF_ONERILERI
    ]

    filtre_uyarilari = [
        f"{ad}: Kişisel filtrenizde bulunuyor. Ürün etiketinde kontrol edin."
        for ad in filtreler
    ]

    return {
        "basarili": True,
        "yontem": "kural_tabanli_v2",
        "gorsel_oneriler": gorsel_oneri_olustur(gorunum),
        "gorsel_analiz_mevcut": analiz_id is not None,
        "gorsel_analiz_id": analiz_id,
        "gorsel_analiz_tarihi": analiz_tarihi,
        "gorsel_analiz_mesaji": (
            "Son başarılı bölgesel cilt analiziniz değerlendirildi."
            if analiz_id is not None
            else "Görsel öneriler için cilt analizi yapabilirsiniz."
        ),
        "profil_tamamlandi": profil_tamamlandi,
        "cilt_tipi": cilt_tipi or "Bilinmiyor",
        "hassasiyet": hassasiyet or "Bilinmiyor",
        "sabah": sabah,
        "aksam": aksam,
        "oneriler": oneriler,
        "hedef_onerileri": hedef_onerileri,
        "filtre_uyarilari": filtre_uyarilari,
        "profil_mesaji": (
            "Öneriler cilt profilinize göre hazırlandı."
            if profil_tamamlandi
            else "Daha kişisel öneriler için cilt profilinizi tamamlayın."
        ),
        "uyari": (
            "Öneriler beyan ettiğiniz bilgilere ve varsa deneysel görüntü analizi bulgularına dayanır. "
            "Tıbbi teşhis veya tedavi niteliği taşımaz. "
            "Ürünlerin kişisel filtrelerinize uygunluğu "
            "içerik analiziyle ayrıca kontrol edilmelidir."
        )
    }


@router.get("/oneriler")
def bakim_onerilerini_getir(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    profil = db.scalar(
        select(CiltProfili).where(
            CiltProfili.kullanici_id == kullanici.id
        )
    )

    filtreler = db.scalars(
        select(KisiselFiltre).where(
            KisiselFiltre.kullanici_id == kullanici.id
        ).order_by(KisiselFiltre.id)
    ).all()

    son_analiz = db.scalar(
        select(CiltAnalizi).where(
            CiltAnalizi.kullanici_id == kullanici.id,
            CiltAnalizi.basarili.is_(True),
            CiltAnalizi.model_surumu == "V3"
        ).order_by(
            CiltAnalizi.analiz_tarihi.desc(),
            CiltAnalizi.id.desc()
        ).limit(1)
    )

    return bakim_onerisi_olustur(
        cilt_tipi=profil.cilt_tipi if profil else None,
        hassasiyet=profil.hassasiyet if profil else None,
        hedefler=profil.cilt_hedefleri if profil else [],
        filtreler=[f.icerik_adi for f in filtreler],
        gorunum=son_analiz.gorunum_sonucu if son_analiz else None,
        analiz_id=son_analiz.id if son_analiz else None,
        analiz_tarihi=(
            son_analiz.analiz_tarihi.isoformat()
            if son_analiz and son_analiz.analiz_tarihi
            else None
        )
    )
