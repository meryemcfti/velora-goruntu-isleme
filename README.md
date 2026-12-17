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

