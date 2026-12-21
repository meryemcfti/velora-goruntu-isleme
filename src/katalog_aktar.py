import time
import requests

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from src.database import SessionLocal
from src.models import KozmetikKatalogu
from src.barkod import barkod_gecerli_mi, kozmetik_kategorisi

URL = "https://world.openbeautyfacts.org/api/v2/search"

KATEGORILER = {
    "deodorants": "Deodorant",
    "sunscreens": "Gunes koruyucu",
    "moisturizers": "Nemlendirici",
    "face-creams": "Yuz kremi",
    "cleansers": "Temizleyici",
    "make-up": "Makyaj",
    "shampoos": "Sampuan",
    "body-care": "Vucut bakimi"
}


def aktar():
    toplam = 0

    with SessionLocal() as db:
        for etiket, kategori in KATEGORILER.items():
            print(f"\n{kategori} sorgulaniyor...", flush=True)

            try:
                r = requests.get(
                    URL,
                    params={
                        "categories_tags_en": etiket,
                        "page_size": 100,
                        "fields": (
                            "code,product_name,brands,"
                            "ingredients_text,ingredients_text_en,"
                            "ingredients_text_tr,categories_tags"
                        )
                    },
                    headers={
                        "User-Agent": "Velora/1.0 University Student Project"
                    },
                    timeout=45
                )

                if r.status_code == 429:
                    print("Servis istek siniri. Aktarim durduruldu.")
                    break

                r.raise_for_status()
                urunler = r.json().get("products", [])
                eklenen = 0

                for p in urunler:
                    barkod = str(p.get("code") or "").strip()
                    ad = str(p.get("product_name") or "").strip()
                    marka = str(p.get("brands") or "").strip()
                    kategoriler = p.get("categories_tags") or []

                    icerikler = str(
                        p.get("ingredients_text_tr")
                        or p.get("ingredients_text_en")
                        or p.get("ingredients_text")
                        or ""
                    ).strip()

                    if not barkod_gecerli_mi(barkod):
                        continue

                    if not ad or not icerikler:
                        continue

                    if kozmetik_kategorisi(kategoriler) != "kozmetik":
                        continue

                    sorgu = insert(KozmetikKatalogu).values(
                        barkod=barkod,
                        urun_adi=ad[:255],
                        marka=marka[:150] or None,
                        kategori=kategori,
                        kategoriler=kategoriler,
                        icerikler=icerikler,
                        kaynak="Open Beauty Facts",
                        kaynak_url=(
                            "https://world.openbeautyfacts.org/product/"
                            + barkod
                        )
                    ).on_conflict_do_nothing(
                        index_elements=["barkod"]
                    )

                    sonuc = db.execute(sorgu)
                    eklenen += max(0, sonuc.rowcount)

                db.commit()
                toplam += eklenen

                print(
                    f"Gelen: {len(urunler)} | "
                    f"Yeni kayit: {eklenen}",
                    flush=True
                )

            except Exception as e:
                db.rollback()
                print("Aktarim hatasi:", type(e).__name__, str(e))

            time.sleep(12)

        sayi = db.scalar(
            select(func.count()).select_from(KozmetikKatalogu)
        )

        print("\nAKTARIM TAMAMLANDI")
        print("Yeni eklenen:", toplam)
        print("Toplam katalog:", sayi)


if __name__ == "__main__":
    aktar()
