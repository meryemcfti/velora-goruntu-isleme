import joblib
import re

from pathlib import Path
from functools import lru_cache

MODEL_YOLU = (
    Path(__file__).resolve().parents[1]
    / "models/care_ai_v1.joblib"
)

YANITLAR = {
    "nemlendirme": (
        "Nazik bir temizleyici ve cildinize uygun "
        "nemlendirici kullanabilirsiniz. Nemlendiriciyi "
        "hafif nemli cilde uygulayabilirsiniz."
    ),
    "akne": (
        "Nazik temizleme ve gözenekleri tıkamayan "
        "ürünlere öncelik verin. Sivilceleri sıkmayın. "
        "Kalıcı aknede dermatoloğa danışın."
    ),
    "gozenek": (
        "Gözenek görünümü için düzenli ve nazik "
        "temizleme, nemlendirme ve güneş koruması "
        "uygulayın. Sert peelinglerden kaçının."
    ),
    "leke": (
        "Leke görünümüne yönelik bakımda düzenli "
        "geniş spektrumlu güneş koruması önemlidir. "
        "Değişen veya kalıcı lekeleri dermatoloğa gösterin."
    ),
    "goz_alti": (
        "Göz çevresinde nazik nemlendirme ve güneş "
        "koruması tercih edin. Morluk ve çöküklük "
        "farklı nedenlere bağlı olabilir; kozmetik "
        "bakım bunları tamamen gideremeyebilir."
    ),
    "yaglanma": (
        "Cildinizi aşırı kurutmadan temizleyin. "
        "Hafif yapılı nemlendiricileri tercih edin."
    ),
    "hassasiyet": (
        "Tahriş oluşturan ürünü kullanmayı bırakın. "
        "Nazik ve parfümsüz ürünleri tercih edin. "
        "Kalıcı tahrişte dermatoloğa danışın."
    ),
    "filtre": (
        "Ürünün tam içerik listesini Velora içerik "
        "analizinde kontrol edin. Kişisel filtre "
        "eşleşmesi ürünün kesin güvenli olduğunu göstermez."
    )
}


@lru_cache(maxsize=1)
def model_yukle():
    return joblib.load(MODEL_YOLU)


def yerel_bakim_yaniti(mesaj, baglam=None):
    from src.bakim_asistani import bakim_onerisi_olustur

    baglam = baglam or {}
    model = model_yukle()

    p = model.predict_proba([mesaj])[0]
    i = int(p.argmax())

    konu = str(model.classes_[i])
    skor = float(p[i])

    oneriler = bakim_onerisi_olustur(
        cilt_tipi=baglam.get("cilt_tipi"),
        hassasiyet=baglam.get("hassasiyet"),
        hedefler=baglam.get("hedefler"),
        filtreler=baglam.get("kisisel_filtreler")
    )

    if re.search(
        r"nefes alam|nefes darl|boğaz.*şiş|"
        r"dil.*şiş|bayıl",
        mesaj.casefold()
    ):
        cevap = (
            "Bu belirtiler acil değerlendirme gerektirebilir. "
            "112'yi arayın veya acil sağlık yardımı alın."
        )
        konu = "guvenlik"

    elif skor < 0.65 or konu == "kapsam_disi":
        cevap = (
            "Sorunuzu yeterince anlayamadım veya "
            "bakım kapsamım dışında. Nemlendirme, "
            "gözenek, leke, göz altı, sivilce, "
            "hassasiyet veya bakım rutini hakkında "
            "daha açık bir soru sorabilirsiniz."
        )

    elif konu in ("sabah", "aksam"):
        cevap = (
            "Bakım sıranız:\n"
            + "\n".join(
                f"{j}. {ad}"
                for j, ad in enumerate(
                    oneriler[konu], 1
                )
            )
        )

    else:
        cevap = YANITLAR.get(
            konu, "Sorunuzu biraz daha açıklayabilir misiniz?"
        )

    if (
        baglam
        and skor >= 0.65
        and konu not in ("kapsam_disi", "guvenlik")
    ):
        cevap += (
            "\n\nProfilinize özel öneri:\n"
            + "\n".join(oneriler["oneriler"])
        )

        if konu == "filtre":
            cevap += "\n" + "\n".join(
                oneriler["filtre_uyarilari"]
            )

    return {
        "basarili": True,
        "cevap": cevap,
        "konu": konu,
        "model_skoru": round(skor, 4),
        "model": "Velora Care AI V1",
        "yontem": "yerel_nlp",
        "harici_servis": False,
        "profil_kullanildi": bool(baglam),
        "uyari": (
            "Tıbbi teşhis veya tedavi niteliğinde değildir."
        )
    }
