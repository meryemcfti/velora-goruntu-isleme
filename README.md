
# Velora — Görüntü İşleme

Velora, görüntü işleme ve yapay zekâ teknolojilerinden
yararlanarak cilt görünümünün ve kozmetik ürün içeriklerinin
değerlendirilmesini amaçlayan, kişiselleştirilmiş bakım
odaklı bir mobil uygulama projesidir.

Bu depo, Velora'nın görüntü işleme, makine öğrenmesi,
veri tabanı ve sunucu tarafındaki bileşenlerini içermektedir.

## Proje Özellikleri

- Görüntü ön işleme ve kalite değerlendirmesi
- Otomatik yüz tespiti
- Görüntülerden özellik çıkarımı
- Makine öğrenmesi tabanlı görüntü sınıflandırma
- Cilt görünümü analizi
- OCR ile kozmetik ürün etiketi okuma
- Kaynaklara dayalı kozmetik içerik analizi
- Kişiselleştirilmiş içerik filtreleme
- İlişkisel veri tabanı altyapısı
- REST API ve Android uygulaması entegrasyonu

## Kullanılan Teknolojiler

### Görüntü İşleme ve Yapay Zekâ

- Python 3.12
- Anaconda
- Jupyter Notebook
- OpenCV
- NumPy
- Matplotlib
- Scikit-learn
- Scikit-image
- Tesseract OCR

### Sunucu ve Veri Tabanı

- FastAPI
- Uvicorn
- PostgreSQL
- SQLAlchemy
- Alembic
- Docker
- Psycopg

## Proje Yapısı

| Dosya / Dizin | Açıklama |
|---|---|
| `src/` | Uygulama modülleri ve API |
| `models/` | Makine öğrenmesi modelleri |
| `data/` | Veri kaynakları |
| `alembic/` | Veri tabanı migration dosyaları |
| `tests/` | Sistem testleri |
| `.ipynb` dosyaları | Araştırma ve geliştirme çalışmaları |
| `requirements.txt` | Python bağımlılıkları |
| `compose.yaml` | Docker yapılandırması |
| `.env.example` | Örnek ortam yapılandırması |

## Kurulum

### Python Ortamı

```bash
conda create -n velora --override-channels -c conda-forge python=3.12 -y
conda activate velora
python -m pip install -r requirements.txt
```

### OCR Kurulumu (macOS)

```bash
brew install tesseract
```

### Veri Tabanı Kurulumu

Docker Desktop çalışır durumda olmalıdır.

İlk kurulumda `.env.example` dosyasından kişisel bir
`.env` dosyası oluşturulmalı ve örnek parola güçlü,
benzersiz bir parola ile değiştirilmelidir.

```bash
docker compose up -d
python -m alembic upgrade head
```

Mevcut kurulumlarda ortam değişkenleri korunmalıdır.

### API Sunucusunun Başlatılması

```bash
python -m uvicorn src.api:app --reload --port 8000
```

## Mobil Uygulama

Velora'nın Android uygulaması ayrı bir GitHub deposunda
geliştirilmektedir.

[Velora — Mobil Programlama](https://github.com/meryemcfti/velora-mobil-programlama)

## Proje Durumu

Velora aktif geliştirme aşamasındadır.

Görüntü işleme, makine öğrenmesi, kozmetik içerik analizi,
mobil uygulama entegrasyonu ve veri tabanı altyapısına
yönelik geliştirme ve test çalışmaları sürdürülmektedir.

## Kaynaklar ve Atıflar

- OpenCV Zoo — YuNet Face Detection
- Scikit-image
- Wikimedia Commons
- Tesseract OCR
- COSMILE Europe

YuNet modeline ait lisans bilgisi `models/YuNet-LICENSE.txt`
dosyasında bulunmaktadır. Kullanılan veri kaynaklarına
ait kaynak ve lisans bilgileri proje kapsamında
ayrıca kayıt altına alınmaktadır.

## Sınırlamalar

Velora tıbbi teşhis veya tedavi amacı taşımaz.

Cilt görünümü değerlendirmeleri klinik sonuç niteliğinde
değildir. Kozmetik içerik analizleri, herhangi bir ürünün
kesin olarak güvenli veya zararlı olduğunu garanti etmez.

Makine öğrenmesi modellerinin gerçek dünya koşullarındaki
performansına yönelik doğrulama çalışmaları devam etmektedir.

## Kullanici yonetimi ve analiz kayitlari

- Argon2id ile guvenli sifre hashleme
- JWT tabanli kimlik dogrulama
- Kullanici kayit ve giris sistemi
- Cilt profili olusturma ve guncelleme
- Kisisel kozmetik icerik filtreleri
- Cilt ve kozmetik analiz gecmisi
- PostgreSQL veri kaliciligi
- Kullanici bazli veri izolasyonu
- Onaylanan kozmetik analizlerinin kaydedilmesi

### Guvenlik

JWT gizli anahtari .env dosyasinda saklanir.
Kurulumda .env.example dosyasindaki JWT ayarlari
tamamlanmali ve benzersiz bir gizli anahtar uretilmelidir.

### Test sonuclari

- Guvenlik ve API testleri: 13/13
- CRUD testleri: 4/4
- Veri butunlugu testleri: 7/7
- Veri kaliciligi testleri: 4/4
- Toplam: 28/28 basarili

### Test komutlari

```bash
python -m unittest discover -s tests -v
python -m tests.test_database
python -m tests.test_constraints
python -m tests.test_persistence
```
