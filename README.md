# Velora — Görüntü İşleme

Velora, görüntü işleme ve yapay zekâ yöntemlerinden yararlanarak
cilt özelliklerini ve kozmetik ürün içeriklerini değerlendirmeyi
hedefleyen mobil bir uygulama projesidir.

## Kullanılan teknolojiler

- Python 3.12
- Anaconda
- Jupyter Notebook
- OpenCV
- NumPy
- Matplotlib

## Kurulum

```bash
conda create -n velora --override-channels -c conda-forge python=3.12 -y
conda activate velora
python -m pip install -r requirements.txt
```

## Proje dosyaları

- `01_goruntu_on_isleme.ipynb`: Görüntü işleme deneyleri
- `src/goruntu_isleme.py`: Tekrar kullanılabilir görüntü işleme fonksiyonları
- `requirements.txt`: Proje bağımlılıkları

## Geliştirme günlüğü

### 16 Aralık 2026

- Projeye özel Python çalışma ortamı oluşturuldu.
- NumPy ile örnek görüntü matrisi oluşturuldu.
- Görüntü gri seviyeye dönüştürüldü.
- Gaussian filtreleme uygulandı.
- Görüntü işleme fonksiyonları modüler hale getirildi.
- İlk görüntü ön işleme testi başarıyla tamamlandı.

## Geliştirilmesi planlanan özellikler

- Yüz tespiti ve görüntü kalitesi kontrolü
- Görüntülerden özellik çıkarımı
- Yapay zekâ modelinin eğitilmesi ve test edilmesi
- OCR ile kozmetik ürün içeriklerinin okunması
- İçeriklerin kaynaklara dayalı değerlendirilmesi
- Android uygulamasıyla entegrasyon

## Mobil uygulama

https://github.com/meryemcfti/velora-mobil-programlama

## Sınırlamalar

Velora geliştirme aşamasındadır. Tıbbi teşhis koymayı
veya bir ürünün kesin olarak güvenli olduğunu belirlemeyi amaçlamaz.
## 17 Aralik 2026 - Goruntu Dogrulama ve Yuz Tespiti

- Parlaklik, standart sapma ve keskinlik olcumleri kullanildi.
- Gecersiz ve dusuk kaliteli goruntuler icin giris kontrolleri eklendi.
- Sekiz farkli goruntu dogrulama senaryosu test edildi.
- Onceden egitilmis YuNet ONNX yuz tespit modeli entegre edildi.
- ROI yaklasimi ile yuz bolgesi otomatik olarak kirpildi.
- Tek yuz, birden fazla yuz, bos goruntu ve gecersiz veri testleri yapildi.
- Yuz tespiti ve kirpma islemleri ayri Python modulune aktarildi.

### Model ve test verisi kaynaklari

- YuNet: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
- Model lisansi: MIT (models/YuNet-LICENSE.txt)
- Test fotografi: NASA astronaut ornegi, scikit-image.
- YuNet hazir egitilmis bir modeldir. Bu asamada yeniden egitilmemistir.
- Goruntu kalitesi esikleri deneyseldir ve gercek verilerle kalibre edilmelidir.



## 17 Aralik 2026 - Ozellik Cikarimi ve SVM V1

- Goruntulerden alti sayisal ozellik cikarildi.
- Parlaklik ve renk doygunlugu icin ortalama ve standart sapma kullanildi.
- Laplacian varyansi ile keskinlik olculdu.
- Canny algoritmasi ile kenar yogunlugu hesaplandi.
- Sekiz kaynak goruntuden 384 etiketli ornek olusturuldu.
- Veriler kaynak goruntulere gore egitim ve test kumelerine ayrildi.
- StandardScaler ile ozellikler standardize edildi.
- SVM algoritmasi ile goruntu kalitesi siniflandirildi.
- Confusion Matrix, Precision, Recall ve F1 skoru hesaplandi.
- Test dogrulugu: %100 (96 ornek).
- Capraz dogrulama ortalama F1: %96.47.
- F1 standart sapmasi: 0.03054.
- Harici yuz goruntusu testi: 4/4 basarili.
- Model Joblib, degerlendirme sonuclari JSON ile kaydedildi.

Sinirlilik: Veri seti az sayida kaynak goruntuden
uretilmistir. Sonuclar gercek dunya basarisini
garanti etmez. Model cilt hastaligi tespiti degil,
fotograf kalitesi siniflandirmasi yapmaktadir.


## 17 Aralik 2026 - V2 Model Egitimi

- Wikimedia Commons kaynakli 80 farkli goruntu kullanildi.
- Goruntu kaynaklari ve lisans bilgileri kaydedildi.
- Data Augmentation ile 3172 ornek olusturuldu.
- Gaussian Blur ve Motion Blur uygulandi.
- Dort sinif icin 793'er ornek elde edildi.
- Kaynak ve fotografci bazli veri ayrimi yapildi.
- Bes katli capraz dogrulama uygulandi.
- SVM F1: %92.57
- Random Forest F1: %92.63
- Logistic Regression F1: %91.71
- Random Forest en yuksek ortalama F1 ile secildi.
- Ayni 760 test orneginde V1 dogrulugu: %66.84
- V2 dogrulugu: %88.82
- Dogruluk artisi: 21.97 yuzde puan.
- Kalitesiz olup normal kabul edilen ornekler 213'ten 33'e dustu.
- Normal goruntulerde yanlis ret sayisi 14'ten 38'e cikti.
- Model Joblib, deney sonuclari JSON ile kaydedildi.

Sinirlilik: Kalite etiketleri simulasyonla uretilmistir.
Gercek kamera goruntuleriyle bagimsiz dogrulama gereklidir.

## Cilt Analizi ve Kozmetik Icerik Analizi

### 18 Aralik 2026 Gelistirmeleri

- Random Forest V2 modelinin analiz modulune entegrasyonu.
- Yuz tespiti ve otomatik yuz kirpma.
- Cilt gorunumune ait renk, parlaklik ve doku olcumleri.
- Tesseract ile urun etiketi okuma.
- CLAHE ve keskinlestirme ile OCR iyilestirmesi.
- CER ve WER ile OCR performans degerlendirmesi.
- 21 kayitlik baslangic INCI veritabani.
- Icerik isimlerinin normalizasyonu ve eslestirilmesi.
- Olasi yazim hatalari icin duzeltme onerileri.
- Kullanici onayli icerik analizi.
- Kisisel icerik filtreleme sistemi.

### OCR Deney Sonuclari

Tek bir gercek urun etiketi uzerinde:

| Yontem | CER | WER |
|---|---:|---:|
| Gri tonlama | %72.76 | %75.38 |
| CLAHE | %8.95 | %15.38 |
| Adaptif esikleme | %64.00 | %81.54 |
| Keskinlestirme | %7.24 | %16.92 |

Bu sonuclar tek bir gelistirme fotografina aittir.
Bagimsiz urun testleri ve otomatik icerik bolgesi
tespiti sonraki gelistirme asamalarindadir.

### OCR Kurulumu (macOS)

- brew install tesseract
- conda activate velora
- python -m pip install -r requirements.txt

### Sinirlamalar

Cilt analizi tibbi tani niteliginde degildir.
Icerik analizi urun guvenligi garantisi vermez.
Kisisel filtreler kullanicinin belirledigi
iceriklerle eslestirme yapar.
