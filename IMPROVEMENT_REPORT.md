# ADAS Risk & Validation Lab — İyileştirme raporu

Bu rapor, [AUDIT_REPORT.md](AUDIT_REPORT.md) içindeki 380d261 sürümünün bulgularını izler. Denetimde Critical bulgu yoktu. İki High bulgu ve davranışı doğrudan etkileyen Medium sorunlar giderildi. CLI komutları, sekiz senaryo, CSV giriş alanları, özet ve kare tablosu sütunları korundu. `experiment.json` mevcut alanların yanında sürüm bilgisi de içeriyor.

## Değişiklikler ve doğrulama

| Bulgu | Değişiklik ve dosyalar | Doğrulama |
|---|---|---|
| **H1 · High** Aynı tehlikede tekrar uyarı | Aktif bölüm, onay sayısı kadar ardışık geçerli ve uyarıya uygun olmayan kareyle yeniden kuruluyor. En az iki kare gerekiyor. Eksik/geçersiz kare ve yeniden uygun risk temizlenme sayacını kesiyor. İz zaman aşımı, cooldown ve acil uyarı kuralları korunuyor. [warnings.py](adas_lab/warnings.py), [test_core.py](tests/test_core.py), [test_validation.py](tests/test_validation.py) | Seed 14'te yalnızca 3,4 s uyarısı kaldı. Ayrı bir tehlike, iki geçerli temiz kareden sonra yeniden uyarı üretti. Tek temiz kare ve araya giren eksik kare bölümü yeniden kurmadı. Varsayılan EMA taramasında FP 8 → 0. |
| **H2 · High** Geçersiz deney verisiyle yanlış metrik | Pozitif, sonlu deney süresi ve kapsanan zaman aralığı doğrulanıyor. Uyarı ve referans aralıkları deney içinde kalmalı. Mutlak saatin sıfırdan başlaması gerekmiyor. Boş/eksik eşli koşu ve etiketsiz `None` reddediliyor. Etiketli negatif koşu için boş tuple geçerli. [validation.py](adas_lab/validation.py), [models.py](adas_lab/models.py), [test_validation.py](tests/test_validation.py) | Negatif, sıfır, NaN ve sonsuz süreler; deney dışı veya ters aralıklar; deney dışı ve geçersiz olay zamanları; boş ve etiketsiz koşular test edildi. Başlangıç/bitiş eşitliği ve çakışan pencerelerin en erken bitiş kuralı doğrulandı. |
| **M1 · Medium** Geçersiz mesafe MAE'yi bozuyor | Yalnızca sonlu pozitif ölçüm ve sonlu referanstan gelen sonlu hata MAE'ye dahil. Kullanılabilir çift yoksa `None`. Bu filtre, riskin güven eşiğinden bağımsız bir ölçüm kalitesi hesabı. [validation.py](adas_lab/validation.py), [test_validation.py](tests/test_validation.py) | 2 ve 4 m geçerli hata, NaN/sonsuz/geçersiz mesafe ve sonsuz referansla birlikte verildiğinde MAE **3 m**. Hiç çift yokken `None`. |
| **M2 · Medium, L2 · Low** Zaman sınırı ve sayısal taşma | Türevin ya da EMA sonucunun sonlu olmadığı durumda hız temizleniyor ve son geçerli ölçüm yeni başlangıç oluyor. Pozitif hızla sayısal olarak tanımsız TTC geçersiz CAUTION. Expiry ve cooldown sınırında kayan nokta yuvarlaması için 1 ps mutlak tolerans var. Geçersiz uyarı saati durum yaratmıyor. [config.py](adas_lab/config.py), [tracking.py](adas_lab/tracking.py), [warnings.py](adas_lab/warnings.py), [risk.py](adas_lab/risk.py), [test_core.py](tests/test_core.py) | 1e−308 s farkla türev taşınca hız bilinmiyor; sonraki normal ölçümle −10 m/s hesaplandı. 0,3 s expiry sınırında iz korundu, sınır aşıldığında silindi. Cooldown tam sınırda tamamlandı. TTC'nin sıfıra yuvarlandığı pozitif girdide SAFE dönmedi. |
| **M7 · Medium** Olay sayısı tek başına doğruluğu test etmiyor | Sekiz senaryoda eşleşme sayıları doğrulanıyor. Hata durumları, pencere eşleme, koşu kapsamı, CSV/CLI ve uyarı durum geçişleri için regresyon testleri eklendi. [test_core.py](tests/test_core.py), [test_validation.py](tests/test_validation.py) | Pytest 24 → **47 geçen test**. Eski tek temiz kare varsayımı, gerçekten sona eren bölümün davranışını ölçen testle değiştirildi. |
| **M8 · Medium** CLI ve CSV hataları | Negatif seed, geçersiz JSON, nesne olmayan JSON, geçersiz ayar ve yazma hataları CLI kullanım mesajıyla sonuçlanıyor. CSV başlığı satır gelmeden doğrulanıyor. Ölçüm şeması kontrolü ile güven eşiği ayrıldı. [__main__.py](adas_lab/__main__.py), [providers.py](adas_lab/providers.py), [models.py](adas_lab/models.py), [tracking.py](adas_lab/tracking.py), [test_core.py](tests/test_core.py), [test_validation.py](tests/test_validation.py) | Negatif seed ve hatalı JSON çıkış kodu 2 ve traceback içermeyen hata mesajıyla reddedildi. Bozuk CSV başlığı ve NaN satırı reddedildi. Var olan örnek CSV ve CLI çıktı biçimleri testleri geçti. |
| **M9 · Medium, kısmen** Kurulum aracı ve deney izlenebilirliği | Yerel sanal ortamın pip sürümü 25.0.1 → 26.3.1. CLI deney kaydına Python, NumPy ve Pandas sürümleri eklendi. [__main__.py](adas_lab/__main__.py), [test_validation.py](tests/test_validation.py), [README.md](README.md) | Yerel ortamda `pip check` geçti. Kurulu paketlerin yeniden taramasında bilinen kayıt bulunmadı. Otomatik CLI testi sürüm alanını doğruladı. Gereksinim aralıkları ve CI kurulumu değişmedi. |
| **L3 · Low, kısmen** Hatalı form önceki sonucu gizliyor | Geçersiz TTC ayarı girildiğinde önceki geçerli deney görünür kalıyor. Geçersiz risk kartı ve ayrıntısı aynı UNKNOWN etiketini kullanıyor. [app.py](app.py), [test_validation.py](tests/test_validation.py) | Streamlit AppTest geçerli ayarla tekrar deney yaptı, geçersiz ayar girildiğinde hata mesajını, önceki metrikleri ve önceki uygulanan ayarı doğruladı. İndirme şemaları korunuyor. |

[README](README.md), [mimari açıklaması](docs/architecture.md) ve [CSV sözleşmesi](docs/data.md) güncellendi. Uyarı seviyesi, simülasyon kapsamı ve paket sınırları için yeni bir mimari katman eklenmedi.

## Yeniden ölçülen deneyler

Python 3.12.14, NumPy 2.5.5, Pandas 2.3.3. Varsayılan ayarlar, seed 42 ve 488 kare. Olay zamanları ile README'de yer alan gecikmeler aynı kaldı.

| Senaryo | Uyarı (s) | TP / FP / FN | Gecikme (s) | Mesafe MAE (m) |
|---|---:|---:|---:|---:|
| approach | 3,50 | 1 / 0 / 0 | 0,25 | 0 |
| braking | 4,40 | 1 / 0 / 0 | 0,50 | 0 |
| adjacent | — | 0 / 0 / 0 | — | 0 |
| receding | — | 0 / 0 / 0 | — | 0 |
| pedestrian | 3,60 | 1 / 0 / 0 | 0,20 | 0 |
| following | — | 0 / 0 / 0 | — | 0 |
| dropout | 3,90 | 1 / 0 / 0 | 0,65 | 0 |
| noisy | 3,30 | 1 / 0 / 0 | 0,05 | 0,118928 |

Havuzlanmış precision, recall ve F1 **1,0**, yanlış alarm oranı **0/dk**. İki koşuda zamanlama dışındaki kareler, olaylar ve metrikler aynı çıktı. Tek CLI koşusunda frenleme işlem süresi ortalaması **6,60 µs**, p95 **14,07 µs**. İşlem süresi takip, risk ve uyarı güncellemelerini kapsıyor. Host yükü sabitlenmediği için bu ölçüm denetim öncesine göre performans farkını izole etmiyor.

| `noisy`, seed 0–99 | Denetim TP / FP / FN | Düzeltme sonrası TP / FP / FN |
|---|---:|---:|
| EMA α=0,25 | 100 / 8 / 0 | **100 / 0 / 0** |
| Filtresiz α=1 | 100 / 82 / 0 | **99 / 2 / 1** |

Filtresiz koşulda seed 47'nin 2,8 s uyarısı etiket penceresinden önce kaldı ve daha sonra eşleşen bir olay çıkmadı. Seed 64'te 3,1 s erken uyarıdan sonra 5,1 s uyarısı eşleşti. İki koşulun ortalama mesafe MAE'si **0,1412 m**. Kapanma hızı MAE'si EMA ile **0,440 m/s**, filtresiz **1,981 m/s**. Tarama, tek hareket profili ve tek gürültü modeli için geçerli.

| Parametre değişikliği, seed 42 | TP / FP / FN | Gözlem |
|---|---:|---|
| α=1 | 5 / 0 / 0 | Braking 0,10 s erken uyardı, noisy tek uyarı verdi. |
| `configs/early.json` | 2 / 3 / 3 | Üç erken uyarı pencere dışı kaldı. |
| Expiry 0,3 s | 5 / 0 / 0 | Dropout uyarısı 4,0 s, gecikme 0,75 s. |
| Minimum güven 0,96 | 0 / 0 / 5 | 0,95 güvenli gözlemler risk için elverişsiz. |
| Koridor yarı genişliği 4 m | 5 / 1 / 0 | Komşu şeritte 3,5 s uyarısı. |
| Onay 5 kare | 5 / 0 / 0 | Beş uyarı varsayılana göre 0,20 s gecikti. |

## Kontroller ve kalan sınırlamalar

- `python -m pytest -q`: **47 geçti**. Streamlit AppTest bu sayıya dahil.
- `ruff check .` ve `ruff format --check .`: geçti.
- Coverage.py, test paketi ve ayrı varsayılan CLI koşusu birlikte: **445/462 ifade (%96,32)**, **126/138 dal (%91,30)**.
- CLI, varsayılan ve erken ayarla CSV/JSON dosyaları üretti. `pip check` bağımlılık uyuşmazlığı bildirmedi. `pip-audit 2.10.1` güncel yerel sanal ortamda bilinen güvenlik kaydı bildirmedi. Tarama, kurulu sürümler ve tarama veritabanıyla sınırlı.
- Ayrı bir temiz Python 3.12 sanal ortamına `requirements.txt` kuruldu. Bu ortamda da **47 test**, Ruff, `pip check` ve `pip-audit` kontrolleri geçti.
- Python 3.11, yeni değişikliklerle bu ortamda çalıştırılmadı. Denetim raporundaki GitHub Actions sonuçları önceki commit'e ait.
- **M3–M6:** Tek hedef, sabit koridor, bölüm başına tek olay, kare sayısına göre onay ve sabit referans pencereleri mevcut kapsamın parçası. 5/10/20/40 Hz frenleme deneyinde gecikme yine sırasıyla 0,90/0,50/0,30/0,20 s. Filtre, etiketler ve ayar duyarlılığı gerçek sürüş performansını temsil etmiyor.
- **M9, L1, L3, L4:** Tam bağımlılık kilidi oluşturulmadı. Uzun süreli akış için kimlik ve bellek politikası, dashboard indirmelerinde deney meta verisi ve büyük ölçekli veri optimizasyonu eklenmedi. Projenin normal girişi sekiz kısa sentetik koşu olarak kaldı.
