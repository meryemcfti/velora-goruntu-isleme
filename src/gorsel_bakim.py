BOLGE_ADLARI = {
    "alin": "Alın",
    "burun": "Burun",
    "cene": "Çene",
    "sol_yanak": "Sol yanak",
    "sag_yanak": "Sağ yanak",
    "sol_goz_alti": "Sol göz altı",
    "sag_goz_alti": "Sağ göz altı"
}

BULGU_ONERILERI = {
    "kizariklik": (
        "Kızarıklık görünümü",
        "Nazik bakım uygulayın ve tahriş edici ürünlerden kaçının."
    ),
    "sivilce": (
        "Sivilce görünümü",
        "Gözenekleri tıkamayan ürünleri tercih edin. Kalıcı şikayetlerde dermatoloğa danışın."
    ),
    "gozenek": (
        "Gözenek görünümü",
        "Dengeli temizleme uygulayın ve sert peelingden kaçının."
    ),
    "morluk_gorunumu": (
        "Göz altı morluk görünümü",
        "Göz çevresine nazik bakım uygulayın. Renk farklılıklarının birden fazla nedeni olabilir."
    ),
    "golgelenme_gorunumu": (
        "Göz altı gölgelenmesi",
        "Farklı ve dengeli aydınlatmada analizi tekrarlayın. Gölgelenme fiziksel çöküklük ölçümü değildir."
    ),
    "leke": (
        "Leke görünümü",
        "Düzenli güneş korumasına öncelik verin."
    ),
    "doku": (
        "Doku düzensizliği",
        "Nazik temizleme ve düzenli nemlendirmeye öncelik verin."
    ),
    "ince_cizgi": (
        "İnce çizgi görünümü",
        "Nemlendirme ve güneş korumasına öncelik verin."
    )
}

SEVIYE_PUANLARI = {
    "Orta": 1,
    "Belirgin": 2
}


def gorsel_oneri_olustur(gorunum=None):

    if not isinstance(gorunum, dict):
        return []

    bulgular = {}

    for bolge, veriler in gorunum.items():

        if bolge not in BOLGE_ADLARI:
            continue

        if not isinstance(veriler, dict):
            continue

        goz_alti = bolge in (
            "sol_goz_alti",
            "sag_goz_alti"
        )

        if goz_alti and veriler.get("durum") != "tamamlandi":
            continue

        for bulgu, sonuc in veriler.items():

            if bulgu not in BULGU_ONERILERI:
                continue

            if not isinstance(sonuc, dict):
                continue

            if goz_alti:
                if bulgu not in (
                    "morluk_gorunumu",
                    "golgelenme_gorunumu"
                ):
                    continue
            else:
                if sonuc.get("durum") != "tamamlandi":
                    continue

            seviye = sonuc.get("seviye")

            if seviye not in SEVIYE_PUANLARI:
                continue

            baslik, oneri = BULGU_ONERILERI[bulgu]

            if bulgu not in bulgular:
                bulgular[bulgu] = {
                    "bulgu": bulgu,
                    "baslik": baslik,
                    "seviye": seviye,
                    "bolgeler": [],
                    "oneri": oneri
                }

            kayit = bulgular[bulgu]

            kayit["bolgeler"].append(
                BOLGE_ADLARI[bolge]
            )

            if (
                SEVIYE_PUANLARI[seviye]
                > SEVIYE_PUANLARI[kayit["seviye"]]
            ):
                kayit["seviye"] = seviye

    return sorted(
        bulgular.values(),
        key=lambda x: SEVIYE_PUANLARI[x["seviye"]],
        reverse=True
    )
