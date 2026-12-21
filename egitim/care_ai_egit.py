import json
import joblib
from pathlib import Path

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score

konular = {
    "nemlendirme": [
        "cildim çok kuru",
        "yüzüm pul pul dökülüyor",
        "nemlendirici seçmek istiyorum",
        "cildim nemsiz",
        "yüzüm yıkayınca geriliyor",
        "kuru cilt bakımı",
        "cildimi nasıl nemlendirebilirim",
        "kuruluk için bakım",
        "yoğun nemlendirici lazım",
        "cildimde kuruluk var"
    ],
    "akne": [
        "yüzümde sivilceler var",
        "akne görünümünü azaltmak istiyorum",
        "sivilceli cilt bakımı",
        "çenemde sivilce çıkıyor",
        "akneye eğilimli cildim var",
        "sivilceler için bakım rutini",
        "yüzüm sivilcelendi",
        "alnımda sivilceler var",
        "akne görünümü için öneri",
        "sivilceye uygun kozmetik"
    ],
    "gozenek": [
        "gözeneklerim çok belirgin",
        "geniş gözeneklerim var",
        "gözenek görünümü nasıl azalır",
        "burnumdaki gözenekler",
        "gözenek bakımı istiyorum",
        "gözenekler için öneri",
        "yanaklarımda geniş gözenek var",
        "gözeneklerim büyük görünüyor",
        "gözeneklere uygun bakım",
        "belirgin gözenek sorunum var"
    ],
    "leke": [
        "yüzümde koyu lekeler var",
        "cilt lekeleri için bakım",
        "güneş lekelerim var",
        "leke görünümünü azaltmak",
        "cilt tonum eşit değil",
        "yüzümde renk eşitsizliği var",
        "lekeli cilt bakımı",
        "lekeler için öneri istiyorum",
        "yanaklarımda lekeler var",
        "cilt tonu eşitsizliği"
    ],
    "goz_alti": [
        "göz altlarım mor",
        "göz altı morluğu",
        "göz çevrem çok koyu",
        "göz altı bakımı istiyorum",
        "göz altlarım çökük görünüyor",
        "göz çevresine nasıl bakım yaparım",
        "göz altı halkalarım var",
        "göz çevresi için öneri",
        "göz altlarım karanlık",
        "göz altında gölge görünümü"
    ],
    "yaglanma": [
        "cildim çok yağlı",
        "yüzüm çabuk yağlanıyor",
        "yağlı cilt bakımı",
        "burnum çok yağlanıyor",
        "cildimde yağ dengesi",
        "yüzüm sürekli yağlı",
        "yağlanma için bakım",
        "hafif nemlendirici istiyorum",
        "yağlı cilde uygun ürün",
        "alnım çok yağlanıyor"
    ],
    "sabah": [
        "sabah rutinim nasıl olmalı",
        "sabah hangi ürünleri kullanmalıyım",
        "gündüz cilt bakımı",
        "sabah bakım sırası",
        "uyanınca yüzüme ne sürmeliyim",
        "sabah bakım rutini oluştur",
        "güne başlarken cilt bakımı",
        "sabah temizleyici kullanmalı mıyım",
        "gündüz bakım sıralaması",
        "sabahları nasıl bakım yapayım"
    ],
    "aksam": [
        "akşam rutinim nasıl olmalı",
        "gece cilt bakımı",
        "yatmadan önce ne sürmeliyim",
        "akşam bakım sırası",
        "gece rutini oluştur",
        "akşam hangi ürünleri kullanmalıyım",
        "uyumadan önce yüz bakımı",
        "gece bakım önerisi",
        "akşam temizleyici kullanımı",
        "yatmadan önce bakım rutini"
    ],
    "hassasiyet": [
        "cildim çok hassas",
        "ürünler cildimi tahriş ediyor",
        "yüzüm kolay kızarıyor",
        "hassas cilt bakımı",
        "kozmetik ürünler yüzümü yakıyor",
        "cildim ürünlere tepki veriyor",
        "hassasiyete uygun bakım",
        "cildim kolay tahriş oluyor",
        "hassas cilt için öneri",
        "nazik bakım istiyorum"
    ],
    "filtre": [
        "parfümlü ürün kullanabilir miyim",
        "kişisel içerik filtrelerim",
        "alkol içeren ürünler",
        "ürün içeriği bana uygun mu",
        "kaçınmam gereken içerikler",
        "kozmetik içerik kontrolü",
        "alerjim olan içerikler",
        "parfüm içeriğini kontrol et",
        "kişisel filtrelerime uygun ürün",
        "ürün etiketini nasıl kontrol ederim"
    ],
    "kapsam_disi": [
        "bugün hava nasıl",
        "bana yemek tarifi ver",
        "matematik sorusu çöz",
        "telefon almak istiyorum",
        "film önerir misin",
        "futbol maçı ne zaman",
        "python kodu yaz",
        "hangi şehre gideyim",
        "müzik dinlemek istiyorum",
        "araba fiyatları nedir"
    ]
}

X, y = [], []
Xt, yt = [], []

for etiket, cumleler in konular.items():
    for cumle in cumleler[:8]:
        for metin in [
            cumle,
            cumle + " ne önerirsin",
            "merhaba " + cumle,
            cumle + " yardımcı olur musun"
        ]:
            X.append(metin)
            y.append(etiket)

    for cumle in cumleler[8:]:
        Xt.append(cumle)
        yt.append(etiket)

model = Pipeline([
    ("tfidf", TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 5),
        sublinear_tf=True
    )),
    ("siniflandirici", LogisticRegression(
        C=10,
        max_iter=1500,
        random_state=42
    ))
])

model.fit(X, y)
tahmin = model.predict(Xt)

print(classification_report(
    yt, tahmin, zero_division=0
))

rapor = {
    "egitim_cumlesi": len(X),
    "test_cumlesi": len(Xt),
    "sinif_sayisi": len(konular),
    "test_dogrulugu": accuracy_score(yt, tahmin),
    "algoritma": "TF-IDF + Logistic Regression",
    "veri_turu": "Elle hazirlanmis Turkce ornekler"
}

joblib.dump(model, "models/care_ai_v1.joblib")

Path("models/care_ai_v1_sonuclari.json").write_text(
    json.dumps(rapor, ensure_ascii=False, indent=2)
)

print(json.dumps(rapor, ensure_ascii=False, indent=2))
print("VELORA CARE NLP EGITIMI TAMAMLANDI")

for soru in [
    "Yüzüm çok kuru ne yapabilirim?",
    "Gözeneklerim çok büyük",
    "Göz altlarım neden mor görünüyor?",
    "Gece hangi sırayla bakım yapmalıyım?",
    "Bana yemek tarifi verir misin?"
]:
    p = model.predict_proba([soru])[0]
    i = p.argmax()
    print(soru, "->", model.classes_[i],
          "| skor:", round(float(p[i]), 4))
