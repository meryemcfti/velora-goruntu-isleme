# Velora — Veri ve Model Kaynakları

## Kozmetik içerik verileri

- European Commission CosIng: INCI adları ve kozmetik işlevleri.
- Kullanılan CosIng arşivi: 2016 sürümü.
- Open Beauty Facts: barkod, ürün bilgileri ve içerik adayları.
- Yerel INCI sözlüğü: 23.840 kayıt.
- Open Beauty Facts içerik adayları: 3.568 kayıt.

Kaynak adresleri:

- https://ec.europa.eu/growth/tools-databases/cosing/
- https://world.openbeautyfacts.org/
- https://world.openbeautyfacts.org/data

Genişletilmiş veri dosyalarının yeniden dağıtım koşulları
doğrulanmadan bu dosyalar yayımlanmaz.

CosIng kayıtları güncel mevzuat uygunluğunu veya bir ürünün
kişisel kullanım açısından güvenli olduğunu tek başına göstermez.

## Görüntü kalitesi veri seti

Wikimedia Commons kaynaklı görüntüler ve bu görüntülere
uygulanan sentetik bulanıklık ve aydınlatma dönüşümleri
kullanılmıştır.

Kaynak ve lisans bilgileri models/v2_kaynaklar.json
dosyasında tutulmaktadır.

## Yüz tespiti ve yüz haritası

- OpenCV YuNet
- MediaPipe Face Landmarker

YuNet lisans bildirimi models/YuNet-LICENSE.txt dosyasındadır.
MediaPipe modelinin dağıtım koşulları ayrıca doğrulanmalıdır.

## Projeye özgü modeller

- Velora ANN V3: NumPy ile geliştirilen yapay sinir ağı.
- Velora INCI AI V1: OCR içerik düzeltme adaylarını değerlendiren model.
- Velora Care AI V1: Türkçe bakım sorularını sınıflandıran NLP modeli.

Model sonuçları models klasöründeki JSON raporlarında bulunmaktadır.

## Gerçek ürün testleri

Kişisel olarak çekilen ürün fotoğrafları yerel testlerde
kullanılmıştır ve GitHub deposuna dahil edilmez.

## Sınırlamalar

Velora akademik amaçlı bir yazılım prototipidir.
Cilt analizleri klinik olarak doğrulanmış teşhisler değildir.
Model skorları tıbbi kesinlik veya ürün güvenliği garantisi sunmaz.
