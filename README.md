# Velora | Görüntü İşleme ve Yapay Zekâ

Velora, cilt görüntülerinin bölgesel analizi, kozmetik ürün etiketlerinin okunması ve kişiselleştirilmiş bakım önerilerinin oluşturulması için geliştirilmiş Python tabanlı bir sistemdir.

FastAPI aracılığıyla Android mobil uygulamasına hizmet verir.

## Temel Modüller

- Görüntü doğrulama ve kalite sınıflandırması
- YuNet ile yüz tespiti
- MediaPipe ile yüz haritası
- Adaptif ROI belirleme
- Bölgesel cilt görünümü analizi
- OpenCV ve Tesseract ile OCR
- INCI sözlüğü ve içerik normalizasyonu
- Makine öğrenmesi destekli OCR düzeltmeleri
- Türkçe NLP tabanlı bakım asistanı
- Barkod ve kozmetik katalog sorgulama
- Kişisel içerik filtreleri
- Analiz geçmişi ve bakım yönetimi
- İsteğe bağlı Gemini entegrasyonu

## Görüntü İşleme Akışı

    Görüntü Girişi
           |
    Görüntü Doğrulama
           |
    Özellik Çıkarımı
           |
    Velora ANN V3
           |
    Yüz Tespiti ve Haritalama
           |
    Bölgesel Analiz
           |
    Analiz Sonucu

## Bölgesel Cilt Analizi

Yüz; alın, burun, çene, sağ ve sol yanak, sağ ve sol göz altı olmak üzere yedi bölge üzerinden değerlendirilir.

Kızarıklık, sivilce adayları, gözenek görünümü, göz altı koyuluğu, leke, doku ve ince çizgi görünümü analiz edilir.

## Projeye Özgü Yapay Zekâ Modelleri

### Velora ANN V3

NumPy ile geliştirilen yapay sinir ağıdır.

- Mimari: 6 → 32 → 16 → 4
- Eğitilebilir parametre: 820
- Aktivasyon: ReLU ve Softmax
- Optimizasyon: Adam
- Eğitim yöntemi: Geri yayılım
- Hiperparametre deneyleri: 12
- Veri seti: 3.172 örnek
- Test kümesi: 760 örnek

| Model | Test doğruluğu | Macro F1 |
|---|---:|---:|
| Random Forest V2 | %88,82 | %88,83 |
| Random Forest V3 | %89,34 | %89,32 |
| Velora ANN V3 | %89,21 | %89,02 |

ANN V3, RF V2 modeline kıyasla kalitesiz görüntülerin yanlış kabulünü 33 örnekten 24 örneğe düşürmüştür. Normal görüntülerin yanlış reddi ise 38 örnekten 41 örneğe yükselmiştir.

### Eğitim Grafikleri

![Eğitim Kaybı](models/ann_v3_grafikler/01_kayip.png)

![Doğruluk](models/ann_v3_grafikler/02_dogruluk.png)

![Deneyler](models/ann_v3_grafikler/03_deneyler.png)

![Karışıklık Matrisi](models/ann_v3_grafikler/04_confusion_matrix.png)

### Velora INCI AI V1

OCR kaynaklı yazım hatalarını değerlendiren Random Forest tabanlı aday eşleştirme modelidir. Metin benzerliği ve karakter özelliklerinden oluşan 11 sayısal özellik kullanır.

Sentetik test sorgularında kabul edilen adayların doğruluğu %99,11, kapsama oranı %94,54 olmuştur. Bu sonuç gerçek ürün OCR doğruluğu anlamına gelmez.

### Velora Care AI V1

Türkçe bakım sorularını 11 konu sınıfına ayıran TF-IDF ve Logistic Regression tabanlı NLP modelidir.

22 örnekten oluşan sınırlı test kümesinde 21 doğru sınıflandırma gerçekleştirmiştir (%95,45).

Üretken dil modeli değildir. Sınıflandırma sonuçlarını kural tabanlı bakım önerileriyle birleştirir.

## Kullanılan Teknolojiler

Python, NumPy, OpenCV, MediaPipe, scikit-learn, scikit-image, Tesseract, Matplotlib, FastAPI, PostgreSQL, SQLAlchemy, Alembic ve JWT.

## Proje Yapısı

    src/                 API ve analiz modülleri
    egitim/              Model eğitim kodları
    models/              Modeller ve deney raporları
    data/                Kozmetik içerik verileri
    alembic/             Veri tabanı migration dosyaları
    tests/               Testler
    requirements.txt     Python bağımlılıkları

## Yapay Sinir Ağı Notebook'u

[ANN V3 Eğitim ve Model İnceleme](11_yapay_sinir_agi.ipynb)

Notebook ağ mimarisini, eğitim algoritmasını, hiperparametre deneylerini ve kaydedilmiş sonuçları içerir.

## Kurulum

Python 3.12, PostgreSQL ve Tesseract OCR gereklidir.

    conda create -n velora python=3.12
    conda activate velora
    python -m pip install -r requirements.txt

Yerel PostgreSQL servisini hazırlayın. Veri tabanı bağlantısını ve JWT ayarlarını yerel .env dosyasında tanımlayın.

    alembic upgrade head
    python -m uvicorn src.api:app --host 0.0.0.0 --port 8000

API dokümantasyonu: http://127.0.0.1:8000/docs

Gemini kullanımı isteğe bağlıdır ve ayrı API anahtarı gerektirir.

## Veri Kaynakları

[Veri ve Model Kaynakları](VERI_KAYNAKLARI.md)

Genişletilmiş veri setlerinin dağıtımı kaynakların lisans koşullarına bağlıdır.

## Sınırlamalar

Velora akademik amaçlı bir prototiptir. Model performansları kullanılan test kümelerine özgüdür. Sentetik veriler gerçek dünyadaki tüm koşulları temsil etmez. Cilt analizleri tıbbi teşhis niteliğinde değildir.

## İlgili Proje

[velora-mobil-programlama](https://github.com/meryemcfti/velora-mobil-programlama)


## Yerel Veri ve Model Dosyalari

GitHub surumu temel INCI sozlugu ile dagitilmaktadir.
Genisletilmis INCI sozlugu, icerik adaylari ve INCI AI
model agirliklari dagitim kosullari dogrulanana kadar
yerel ortamda tutulmaktadir.

Bu ek dosyalar bulunmadiginda klasik icerik eslestirme
kullanilir ve otomatik AI duzeltmesi uygulanmaz.

Tam yerel surumun deney sonuclari model raporlarinda
belgelenmistir.

## Final Test ve Doğrulama Sonuçları

23 Aralık 2026 tarihinde gerçekleştirilen kontroller:

| Test grubu | Sonuç |
|---|---:|
| Genel otomatik testler | 102/102 |
| Yeni cilt algoritması testleri | 10/10 |
| Yeni OCR algoritması testleri | 12/12 |
| Yeni INCI AI karar testleri | 10/10 |
| V3/V4 bakım entegrasyonu kontrolleri | 7/7 |
| CRUD kontrolleri | 4/4 |
| Veri kalıcılığı | 4/4 |
| Veri bütünlüğü | 7/7 |
| Temel INCI kurulum kontrolleri | 5/5 |
| ANN çalışma kontrolleri | 7/7 |

Veri tabanı migration sürümü günceldir.
Bağlantı havuzunda iade edilmemiş bağlantı bulunmamıştır.

INCI kurulum kontrolleri, genişletilmiş sözlük ve
INCI AI modeli bulunmayan depo kopyasında yapılmıştır.

Bu kontroller gerçek fotoğraflarla kapsamlı uçtan uca
performans değerlendirmesi yerine geçmez.

## Üyelik ve Demo Ödeme Altyapısı

- Free üyelik: Koleksiyonda en fazla 5 ürün.
- Premium üyelik: Koleksiyon ürün sınırı kaldırılır.
- Aylık Premium: 99,90 TL / 30 gün.
- Yıllık Premium: 999,90 TL / 365 gün.
- Başarılı ve başarısız demo ödeme senaryoları.
- Üyelik süresi, iptal ve ödeme geçmişi kontrolleri.

Ödeme sistemi akademik amaçlı simülasyondur.
Gerçek ödeme veya kart tahsilatı yapılmaz.

Üyelik altyapısındaki 19 kontrol başarılıdır.


## Algoritma ve Deney Raporu

23 Aralık 2026 tarihli OCR ve bölgesel cilt analizi
geliştirmeleri, parametre deneyleri, performans
ölçümleri ve bilimsel sınırlılıklar:

[Algoritma ve Deney Raporu](ALGORITMA_VE_DENEY_RAPORU.md)

Güncel cilt analiz kayıt sürümü V4, bölgesel
analiz yöntemi bolgesel_cilt_analizi_v3'tür.
