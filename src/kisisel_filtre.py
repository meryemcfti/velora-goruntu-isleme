
import json
from pathlib import Path

from src.icerik_analizi import icerik_analiz, normalize


def kisisel_analiz(metin, filtreler=None, onaylandi=False):

    sonuc = icerik_analiz(
        metin,
        onaylandi=onaylandi
    )

    if not sonuc["basarili"]:
        return sonuc

    yol = (
        Path(__file__).resolve().parents[1]
        / "data" / "icerikler.json"
    )

    veritabani = json.loads(
        yol.read_text(encoding="utf-8")
    )

    alternatifler = {}

    for inci, bilgi in veritabani.items():

        for ad in bilgi["alternatif_adlar"]:
            alternatifler[normalize(ad)] = normalize(inci)

    def standart_ad(ad):
        ad = normalize(ad).rstrip(".").strip()
        return alternatifler.get(ad, ad)

    secilenler = {
        standart_ad(ad)
        for ad in (filtreler or [])
    }

    eslesmeler = []

    for icerik in sonuc["sonuclar"]:

        ad = icerik.get("inci", icerik["okunan_ad"])

        eslesti = standart_ad(ad) in secilenler

        icerik["kisisel_eslesme"] = eslesti

        if eslesti:
            eslesmeler.append(ad)

    sonuc["kisisel_eslesmeler"] = eslesmeler

    sonuc["kisisel_eslesme_sayisi"] = len(eslesmeler)

    sonuc["degerlendirme"] = (
        "Sectiginiz iceriklerle eslesme bulundu."
        if eslesmeler
        else "Sectiginiz adlarla eslesme bulunamadi."
    )

    sonuc["uyari"] = (
        "Eslesme bulunmamasi urunun guvenli "
        "oldugu anlamina gelmez."
    )

    return sonuc
