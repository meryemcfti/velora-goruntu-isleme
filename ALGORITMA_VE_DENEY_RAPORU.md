# Velora — Algoritma ve Deney Raporu

**Tarih:** 23 Aralık 2026

## 1. Amaç ve kapsam

Bu çalışma, Velora sistemindeki kozmetik etiketlerinin
optik karakter tanıma (OCR) performansını ve bölgesel
cilt görünümü analizlerinin tutarlılığını geliştirmeyi
amaçlamaktadır.

Geliştirmeler OpenCV, Tesseract, NumPy, MediaPipe,
YuNet ve makine öğrenmesi tabanlı INCI eşleştirme
bileşenleri üzerinde gerçekleştirilmiştir.

## 2. Kozmetik etiketlerinin görüntü işleme akışı

1. Görüntü ve ROI koordinatlarının doğrulanması.
2. Gri seviyeye dönüştürme.
3. Alternatif görüntü ön işleme yöntemleri.
4. Tesseract ile metin çıkarımı.
5. Metin temizleme ve INCI sözlüğü kontrolü.
6. OCR adaylarının puanlanması.
7. En yüksek puanlı adayın seçilmesi.
8. Uygun INCI adaylarının yapay zekâ ile düzeltilmesi.
9. Kullanıcı doğrulaması.

### 2.1. Görüntü ön işleme yöntemleri

| Yöntem | Parametre veya açıklama |
|---|---|
| CLAHE | clipLimit=2.0, 8x8 karo |
| Keskinleştirme | Gaussian sigma=1.2, ağırlıklar 1.5 ve -0.5 |
| Otsu | Otomatik global eşikleme |
| Eğim düzeltme | Uygun çizgilerden eğim tahmini |
| Gri PSM6 | Tek metin bloğu yaklaşımı |
| Gri PSM11 | Dağınık metin yaklaşımı |
| CLAHE PSM11 | Kontrast iyileştirme ve dağınık metin |
| Adaptif Gaussian | Blok boyutu 31, C=10 |
| Büyütme | 1.5 kat, bikübik interpolasyon |

Eğim düzeltme yalnızca uygun eğim tespit edildiğinde
aday yöntemlere eklenmektedir.

### 2.2. OCR aday seçim fonksiyonu

Her aday için aşağıdaki sezgisel puan hesaplanır:

    S = 0.45*C + 30*R + 4*min(N,20) + 5*B

Burada:

- C: OCR güven skoru.
- N: Sözlükle eşleşen içerik sayısı.
- T: Çıkarılan toplam içerik sayısı.
- R: N / max(1,T).
- B: İçerik başlığı bulunmuşsa 1, aksi halde 0.

Amaç yalnızca OCR güven skoruna bağlı kalmadan,
kozmetik içerik bağlamını da aday seçiminde kullanmaktır.

Bu puan bir doğruluk yüzdesi veya kalibre edilmiş
olasılık değildir.

### 2.3. INCI yapay zekâ düzeltmesi

Velora INCI AI V1, Random Forest tabanlı bir
aday değerlendirme modelidir.

RapidFuzz ile en az 85 benzerlik puanına sahip
en fazla 10 aday oluşturulur. Adaylar 11 sayısal
metin özelliği kullanılarak değerlendirilir.

Otomatik düzeltme koşulları:

- Model skoru en az 0.95.
- Farklı ikinci içerik adayına göre skor farkı en az 0.20.
- Sayısal ifadelerin korunması.
- CI renk kodlarının otomatik değiştirilmemesi.
- Bilinen içeriklerin gereksiz değiştirilmemesi.

Model bulunmadığında otomatik AI düzeltmesi uygulanmaz.
Kullanıcı doğrulaması korunur.

Model skorları gerçek dünyadaki hata olasılığının
kesin bir ölçümü değildir.

## 3. OCR deney sonuçları

Yerel test kümesi 13 tam ürün fotoğrafı ve
10 kırpılmış içerik bölgesinden oluşmaktadır.

Bu 23 görüntü 13 farklı ürün fotoğrafı ve bunların
bir bölümünden elde edilen ROI örneklerini içerir.

| Geliştirme aşaması | Tanınan içerik |
|---|---:|
| Başlangıç algoritması | 43 |
| Yeni aday puanlama | 61 |
| Ek OCR yöntemleri | 94 |
| Metin temizleme geliştirmesi | 95 |
| Final algoritması | 95 |

Başlangıca göre sözlük eşleşme sayısındaki artış
yaklaşık yüzde 120.9 olarak hesaplanmıştır.

| Final çalışma kontrolü | Sonuç |
|---|---:|
| İşlenen görüntü | 23/23 |
| Çalışma zamanı hatası | 0 |
| En az bir sözlük eşleşmesi | 20/23 |
| Ortalama süre | 5.03 saniye |
| Maksimum süre | 11.55 saniye |

Deneylerde Gemini kullanılmamıştır.

Bu değerler seçilen OCR adaylarının AI düzeltmesi
öncesindeki sözlük eşleşmelerini ifade eder.
Manuel doğrulanmış tam referans içerik listeleri
bulunmadığından OCR doğruluk oranı, precision,
recall veya karakter hata oranı hesaplanmamıştır.

## 4. Bölgesel cilt analizi

Yüz tespiti YuNet, yüz haritalama MediaPipe ile
gerçekleştirilir. Yüz yedi bölgeye ayrılır.

- Alın
- Burun
- Çene
- Sağ ve sol yanak
- Sağ ve sol göz altı

### 4.1. Kızarıklık

LAB renk uzayının a kanalı üzerinden yanak
referansına göre göreceli renk farklılığı incelenir.

### 4.2. Sivilce adayları

Yerel renk farklılığı, morfolojik işlemler,
kontur alanı ve dairesellik kullanılır.

Sivilce adayları klinik olarak doğrulanmış
akne lezyonları anlamına gelmez.

### 4.3. Gözenek görünümü

Black-hat morfolojik dönüşümü ile küçük koyu
yapılar belirginleştirilir. Bağlı bileşen analizi
ile adayların yoğunluğu hesaplanır.

    Yogunluk = 10000 * aday_sayisi / gecerli_alan

Black-hat çekirdeği 9x9, güncel detay eşiği 18'dir.

### 4.4. Ölçek standardizasyonu

Sivilce ve gözenek analizinde gözler arası
mesafe referans alınır.

    r = clip(240 / goz_mesafesi, 0.1, 1.0)

Görüntü ve bölgesel maskeler uygun ölçekte
yeniden boyutlandırılır.

Küçük görüntüler bu aşamada büyütülmez.

Aday koordinatları hizalanmış görüntünün
koordinat sistemine geri dönüştürülür.

### 4.5. Göz altı morluk görünümü

Göz altı bölgesinin LAB renk değerleri aynı
taraftaki yanak referansı ile karşılaştırılır.

    P = 0.25*K + 0.375*max(0,A) + 0.375*max(0,M)

K: Negatif olmayan koyuluk farkı.
A: Kırmızı renk farkı.
M: Mavi renk farkı.

Seviye eşikleri 5, 10 ve 18 olarak belirlenmiştir.

Gölge görünümü ayrıca parlaklık dağılımının
90. ve 10. yüzdelikleri arasındaki fark ile
değerlendirilir.

Bu ölçüm fiziksel derinlik veya anatomik
çöküklük ölçümü değildir.

### 4.6. Leke adayları

Yerel parlaklık referansı ile piksel parlaklığı
arasındaki fark kullanılır.

Yerel koyuluk eşiği 10 olarak korunmuştur.

Sivilce ve leke adaylarının sınırlayıcı kutuları
karşılaştırılır.

    O = kesisim_alani / min(kutu_alanlari)

Örtüşme oranı en az 0.80 olduğunda çakışan
leke adayı ayrı olarak işaretlenir ve ana
leke aday listesinden çıkarılır.

Bu işlem piksel düzeyinde segmentasyon değildir.
Gerçekten birlikte bulunan bulguları da
bastırma ihtimali bulunmaktadır.

### 4.7. Doku ve ince çizgi

Doku görünümü Laplacian tabanlı yerel
değişim ölçümü ile değerlendirilir.

İnce çizgi adaylarında black-hat dönüşümü
ve geometrik bileşen özellikleri kullanılır.

## 5. Cilt analizi parametre deneyleri

Beş sentetik yüz görüntüsü kullanılmıştır:
normal, sivilceli, gözenekli, göz altı morluklu
ve lekeli örnek.

### 5.1. Ölçek seçimi

200, 240, 280 ve 320 piksel göz mesafesi
referansları deneysel olarak karşılaştırılmıştır.

200 piksel referansında burun bölgesinde
yetersiz veri oluşması nedeniyle 240 piksel
referansı tercih edilmiştir.

### 5.2. Gözenek detay eşiği

240 piksel ölçek referansındaki ortalama
gözenek yoğunluğu sonuçları:

| Eşik | Normal | Gözenekli | Lekeli |
|---:|---:|---:|---:|
| 12 | 5.49 | 81.37 | 47.85 |
| 15 | 1.63 | 66.09 | 21.88 |
| 18 | 0.43 | 48.47 | 10.09 |
| 21 | 0.43 | 24.41 | 3.05 |

18 eşiği, gözenekli örnekte dört bölgenin
belirgin görünümünü korurken normal ve lekeli
örneklerdeki aday yoğunluğunu azaltması
nedeniyle seçilmiştir.

### 5.3. Leke eşiği

| Eşik | Sivilceli örnekte leke | Lekeli örnekte leke |
|---:|---:|---:|
| 6 | 5 | 13 |
| 8 | 3 | 6 |
| 10 | 0 | 5 |
| 12 | 0 | 2 |

10 eşiği, kullanılan deney örneklerinde
daha dengeli sonuç verdiği için korunmuştur.

### 5.4. Diğer deneyler

LAB yerel renk farkları, göz altı maskelerinin
aşındırılması, farklı yüzdelik aralıkları ve
gözenek-leke kutu örtüşmeleri incelenmiştir.

Tutarlı bir iyileşme gösterilemeyen alternatif
yöntemler final algoritmasına dahil edilmemiştir.

## 6. Final cilt analizi doğrulamaları

### 6.1. Çözünürlük

Beş görüntü, dört farklı uzun kenar
çözünürlüğünde test edilmiştir.

| Uzun kenar | Başarılı analiz | Yetersiz ölçüm |
|---:|---:|---:|
| 640 px | 5/5 | 24 |
| 960 px | 5/5 | 0 |
| 1280 px | 5/5 | 0 |
| 1448 px | 5/5 | 0 |

Toplam 20 analizde 140 yüz bölgesi tespit edilmiştir.

İşlem süreleri 0.05 ile 0.77 saniye arasındadır.

Göz altı puanları çözünürlük değişimlerine karşı
görece kararlı olmakla birlikte sivilce, leke
ve gözenek ölçümleri çözünürlükten etkilenmektedir.

### 6.2. Koordinat doğrulaması

20 analizde 563 aday kutusu kontrol edilmiştir.
Görüntü sınırı ve pozitif alan kontrollerinde
hatalı kayıt bulunmamıştır.

Bu test adayların gerçek bulgularla örtüşme
doğruluğunu ölçmemektedir.

### 6.3. Eğik yüz ve bulanıklık

Üç görüntü -25, -15, 0, +15 ve +25 derece
görüntü düzlemi dönüşlerinde test edilmiştir.

- Toplam kabul edilen analiz: 13/15.
- -15, 0 ve +15 derece: 9/9.
- Kabul edilen analizlerde yüz bölgesi: 91/91.
- Bulanık görüntü: reddedildi.

Dönüşlerde yansıma dolgusu kullanılmıştır.
Bu deney üç boyutlu baş pozu doğrulaması değildir.

## 7. Analiz sürümü ve veri bütünlüğü

Güncel kayıt model sürümü V4 olarak belirlenmiştir.

Genel bölgesel yöntem: bolgesel_cilt_analizi_v3.

Eski kayıtlar değiştirilmemiştir. Farklı model
sürümlerinin doğrudan karşılaştırılması engellenir.

Grafiklerde uyumlu model ve ölçüm yöntemleri
kullanılır.

Bu sürüm değişikliği Velora ANN V3 görüntü
kalitesi modelinin yeniden eğitildiği anlamına gelmez.

## 8. Sınırlamalar ve kullanım önerileri

- Velora akademik bir yazılım prototipidir.
- Cilt analizi klinik teşhis değildir.
- Parametreler sınırlı sentetik örnekler üzerinde seçilmiştir.
- Bağımsız cilt doğrulama veri seti kullanılmamıştır.
- Farklı cilt tonları ve çekim koşullarında ek test gerekir.
- Gözenek ve sivilce adayları gerçek anatomik sayımlar değildir.
- Göz altı gölge ölçümü fiziksel derinlik göstermez.
- OCR sonuçlarına ambalaj yazıları karışabilmektedir.
- Kullanıcı içerik listesini doğrulamalıdır.
- Ürün güvenliği yalnızca sözlük eşleşmesiyle belirlenemez.
- Yüzün dik ve görüntünün net olması önerilir.
- Deneylere göre uzun kenarın en az 960 piksel,
  tercihen 1440 piksel civarında olması önerilir.
- Bu çözünürlük önerisi kesin bir kabul koşulu değildir.

## 9. Tekrarlanabilirlik

Deneyler yerel genişletilmiş INCI sözlüğü ve
mevcut INCI AI modeli kullanılarak gerçekleştirilmiştir.

Kişisel ürün fotoğrafları ve dağıtım koşulları
doğrulanmamış genişletilmiş veri/model dosyaları
GitHub deposunda yayımlanmamaktadır.

Bu nedenle yayımlanan temel sözlük ile aynı OCR
eşleşme sayılarının elde edilmesi garanti edilmez.

Veri kaynakları ve dağıtım sınırlamaları için
[VERI_KAYNAKLARI.md](VERI_KAYNAKLARI.md)
dosyasına bakınız.


## 10. Final otomatik testler

23 Aralık 2026 tarihinde genel regresyon testi
102 otomatik test ile tamamlanmıştır.

| Test grubu | Başarılı |
|---|---:|
| Önceki genel test paketi | 70/70 |
| Koordinat dönüşümü ve sivilce-leke ayrımı | 10/10 |
| OCR temizleme ve ham metin koruma | 12/12 |
| INCI AI otomatik düzeltme kuralları | 10/10 |
| Toplam | 102/102 |

Son genel test süresi 3.446 saniyedir.
Başarısız, hatalı veya atlanan test bulunmamaktadır.

Yeni algoritma testlerinde kontrollü örnekler,
sözlükler ve model skorları kullanılmıştır.
Bu testler klinik doğruluk veya gerçek OCR
başarı oranı ölçümü değildir.

### 10.1. Bakım asistanı entegrasyonu

Bakım asistanı V3 ve V4 analiz kayıtlarını destekler.
Desteklenen sürümler arasından en güncel başarılı
kullanıcı analizi seçilir.

Yedi entegrasyon kontrolü başarılıdır.
Eski V2 ve başarısız analizler dışlanmaktadır.

### 10.2. Veri tabanı bağlantı kontrolü

Son regresyon testi sonunda bağlantı havuzunda
iade edilmemiş bağlantı sayısı sıfırdır.

Test sürecinin bağlantı havuzu kontrollü olarak
kapatılmış ve havuzdaki bağlantı sayısı sıfıra
indirilmiştir.

Bu kontrol çalışan API sunucusunun kapanış
davranışını ayrıca doğrulamamaktadır.

### 10.3. OCR çalışma süreleri

| Görüntü grubu | Görüntü sayısı | Tanınan içerik | Ortalama süre |
|---|---:|---:|---:|
| ROI | 10 | 52 | 2.04 saniye |
| Tam fotoğraf | 13 | 43 | 7.33 saniye |
| Genel | 23 | 95 | 5.03 saniye |

Sonuçlar yerel JSON deney raporundan yeniden
hesaplanarak doğrulanmıştır.
