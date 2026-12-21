from src.cilt_gelisimi import router as gelisim_router
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from src.database import get_db
from src.auth import aktif_kullanici
from src.models import Kullanici
from src.analiz_kayit import (
    router as gecmis_router,
    kullanici_filtreleri,
    cilt_kaydet,
    kozmetik_kaydet
)

app = FastAPI(
    title="Velora API",
    description="Cilt gorunumu ve kozmetik icerik analiz sistemi",
    version="1.0.0"
)


@app.get("/")
def ana_sayfa():
    return {
        "uygulama": "Velora",
        "surum": "1.0.0",
        "mesaj": "Velora API aktif!"
    }


@app.get("/saglik")
def sistem_kontrol():
    return {
        "durum": "aktif",
        "servis": "Velora API"
    }


from io import BytesIO
from threading import Lock

import cv2
import numpy as np

from PIL import Image
from fastapi import File, UploadFile, HTTPException, Form
from pydantic import BaseModel, Field, StrictBool

from src.cilt_analizi import cilt_analiz
from src.hibrit_ocr import hibrit_icerik_oku
from src.icerik_bolgesi import icerik_bolgesi_tespit_v3
from src.kisisel_filtre import kisisel_analiz


MAX_DOSYA_BOYUTU = 10 * 1024 * 1024
MAX_PIKSEL = 20_000_000

cilt_kilidi = Lock()


def fotograf_yukle(dosya):
    veri = dosya.file.read(MAX_DOSYA_BOYUTU + 1)

    if not veri:
        raise HTTPException(
            status_code=400,
            detail="Bos dosya gonderildi."
        )

    if len(veri) > MAX_DOSYA_BOYUTU:
        raise HTTPException(
            status_code=413,
            detail="Fotograf 10 MB sinirini asiyor."
        )

    try:
        with Image.open(BytesIO(veri)) as img:
            if img.format not in ("JPEG", "PNG"):
                raise HTTPException(
                    status_code=415,
                    detail="JPEG veya PNG kullaniniz."
                )

            if img.width * img.height > MAX_PIKSEL:
                raise HTTPException(
                    status_code=413,
                    detail="Fotograf cozunurlugu cok yuksek."
                )
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(
            status_code=400,
            detail="Gecersiz fotograf dosyasi."
        )

    try:
        goruntu = cv2.imdecode(
            np.frombuffer(veri, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )
    except cv2.error:
        goruntu = None

    if goruntu is None:
        raise HTTPException(
            status_code=400,
            detail="Fotograf okunamadi."
        )

    return goruntu


class IcerikIstegi(BaseModel):
    metin: str = Field(min_length=1, max_length=15000)
    onaylandi: StrictBool = False
    filtreler: list[str] = Field(default_factory=list, max_length=100)


@app.post("/cilt-analizi", tags=["Analiz"])
def cilt_analizi_endpoint(
    dosya: UploadFile = File(...),
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    goruntu = fotograf_yukle(dosya)

    with cilt_kilidi:
        sonuc = cilt_analiz(goruntu)

    sonuc["kayit_id"] = cilt_kaydet(
        db, kullanici.id, sonuc
    )

    return sonuc


@app.post("/ocr", tags=["Analiz"], dependencies=[Depends(aktif_kullanici)])
def ocr_endpoint(
    dosya: UploadFile = File(...),
    x1: int | None = Form(None),
    y1: int | None = Form(None),
    x2: int | None = Form(None),
    y2: int | None = Form(None),
    ai_aktif: bool = Form(False)
):
    goruntu = fotograf_yukle(dosya)

    koordinatlar = [x1, y1, x2, y2]
    roi = None

    if any(k is not None for k in koordinatlar):
        if any(k is None for k in koordinatlar):
            raise HTTPException(
                status_code=400,
                detail="Tum kirpma koordinatlarini giriniz."
            )

        h, w = goruntu.shape[:2]

        if not (
            0 <= x1 < x2 <= w
            and 0 <= y1 < y2 <= h
            and x2 - x1 >= 32
            and y2 - y1 >= 32
        ):
            raise HTTPException(
                status_code=400,
                detail="Gecersiz kirpma bolgesi."
            )

        roi = (x1, y1, x2, y2)

    roi_kaynagi = "manuel" if roi is not None else "bulunamadi"

    if roi is None:
        try:
            roi = icerik_bolgesi_tespit_v3(goruntu)
        except (RuntimeError, cv2.error):
            roi = None

        if roi is not None:
            roi_kaynagi = "otomatik_oneri"

    sonuc = hibrit_icerik_oku(
        goruntu,
        roi=roi,
        ai_aktif=ai_aktif,
        manuel_roi=roi_kaynagi == "manuel"
    )

    sonuc["roi"] = [int(k) for k in roi] if roi is not None else None
    sonuc["roi_kaynagi"] = roi_kaynagi
    sonuc["bolge_onayi_gerekli"] = True

    if roi_kaynagi == "bulunamadi":
        sonuc["bolge_uyarisi"] = "Icerik bolgesi bulunamadi. Tam fotograf kullanildi."
    else:
        sonuc["bolge_uyarisi"] = "Icerik listesinin tamamini kontrol ediniz."

    secilen = next(
        (
            aday for aday in sonuc.get("adaylar", [])
            if aday.get("metin") == sonuc.get("metin")
        ),
        {}
    )

    skor = float(secilen.get("ocr_skoru", 0))

    sonuc["ocr_skoru"] = skor
    sonuc["dusuk_guven"] = skor < 65
    sonuc["roi_kullanildi"] = roi is not None
    sonuc["onay_gerekli"] = True

    if sonuc["dusuk_guven"]:
        sonuc["guven_uyarisi"] = (
            "Okuma guveni dusuk. Icerikleri kontrol edin "
            "ve gerekirse yeni fotograf cekin."
        )
    else:
        sonuc["guven_uyarisi"] = (
            "Icerik listesini urun etiketiyle karsilastirip "
            "dogrulayiniz."
        )

    if sonuc.get("ai_kullanildi"):
        sonuc["ocr_skoru"] = None
        sonuc["dusuk_guven"] = True
        sonuc["guven_uyarisi"] = (
            "Yapay zeka ile okundu. "
            "Icerikleri ambalajla karsilastirarak onaylayiniz."
        )
        if roi_kaynagi != "manuel":
            sonuc["roi"] = None
            sonuc["roi_kullanildi"] = False
            sonuc["roi_kaynagi"] = "ai_tam_fotograf"
            sonuc["bolge_uyarisi"] = (
                "Yapay zeka tam fotografi inceledi."
            )

    return sonuc


@app.post("/icerik-analizi", tags=["Analiz"])
def icerik_analizi_endpoint(
    istek: IcerikIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    filtreler = sorted(set(
        kullanici_filtreleri(db, kullanici.id)
        + istek.filtreler
    ))

    sonuc = kisisel_analiz(
        istek.metin,
        filtreler=filtreler,
        onaylandi=istek.onaylandi
    )

    sonuc["uygulanan_filtreler"] = filtreler

    sonuc["kayit_id"] = kozmetik_kaydet(
        db,
        kullanici.id,
        istek.metin,
        sonuc,
        filtreler,
        istek.onaylandi
    )

    return sonuc


from src.auth import router as auth_router
app.include_router(auth_router)


from src.profil import router as profil_router
app.include_router(profil_router)


app.include_router(gecmis_router)
app.include_router(gelisim_router)


from src.inci_sozluk import router as inci_router
app.include_router(inci_router)


from src.bakim_asistani import router as bakim_router
app.include_router(bakim_router)


from src.rutin import router as rutin_router
app.include_router(rutin_router)


from src.barkod import router as barkod_router

app.include_router(barkod_router)


from src.urun_koleksiyonu import router as urun_router

app.include_router(urun_router)


from src.urun_listeleri import router as liste_router

app.include_router(liste_router)


from src.uyelik import router as uyelik_router
app.include_router(uyelik_router)
