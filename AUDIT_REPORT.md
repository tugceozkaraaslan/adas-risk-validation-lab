# ADAS Risk & Validation Lab — Teknik denetim

**İncelenen sürüm:** `380d2614ea08876c5cbddf79cc6d498bae3e609a`, GitHub `main` ile aynı.

**Kapsam:** Python kaynakları, Streamlit arayüzü, testler, CI, paket ve deney ayarları, örnek CSV, lisans ve dokümantasyon. Deneyler ve denetim araçları geçici dizinde çalıştırıldı. Bu rapor dışında proje dosyası değiştirilmedi.

## Sonuç — 77/100

Proje, tek hedefli sentetik sürüşlerde ileri çarpışma uyarılarını incelemek için çalışan ve anlaşılır bir eğitim laboratuvarı. Varsayılan deney, README'deki **5 TP, 0 FP, 0 FN** sonucunu yeniden üretti. Bununla birlikte, aynı fiziksel tehlike sürerken tek bir SAFE örneği uyarıyı yeniden kurabiliyor. Varsayılan ayarla 100 gürültü seed'inin sekizinde bu durum ek uyarı üretti. Doğrulama işlevlerinin girdileri de yeterince korunmuyor. Örneğin, negatif deney süresi negatif yanlış alarm oranına ve deney süresinin dışındaki bir olay TP sonucuna dönüşebiliyor.

| Alan | Puan / 100 | Ağırlık | Gerekçe |
|---|---:|---:|---|
| Yazılım mimarisi | 80 | %15 | Ayrı hesaplama modülleri ve ortak çalıştırma akışı. Tek hedefe ve etiketli sentetik veriye gömülü runner. |
| Algoritma doğruluğu | 72 | %25 | Temel denklemler doğru. Gürültüde tekrar uyarısı, zaman sınırı ve geçersiz girdi sorunları ölçüldü. |
| Kod kalitesi | 77 | %15 | Okunabilir veri sınıfları ve küçük fonksiyonlar. Girdi sözleşmeleri, hata mesajları ve metrik tipleri kısmen eksik. |
| Test yeterliliği | 76 | %20 | Testler ve CI yeşil, kapsam yüksek. Olay eşleşmesinin doğruluğu ve durum geçişleri yeterince sabitlenmemiş. |
| Güvenlik ve işletim | 73 | %10 | Dar uygulama yüzeyi ve salt okunur CI izinleri. Kurulum aracı tarama bulguları ve girdi sınırları var. |
| Dokümantasyon | 86 | %15 | Formüller, yöntem ve sentetik kapsam açık. Eşik davranışları ve deney kaydı ayrıntıları tamamlanabilir. |

Ağırlıklı sonuç **76,95 → 77/100**. Puan, incelenen eğitim prototipinin mühendislik kalitesini ifade eder.

## Mimari ve kod kalitesi

- **Sorumluluk ayrımı ve uyum:** [models.py:7](adas_lab/models.py#L7) değişmez mesajlar tanımlar. Takip, TTC, risk ve uyarı ayrı modüllerdedir. Risk kararı fonksiyon olarak test edilebilir, her deney takip ve uyarı durumunu yeniden oluşturur. [CLI:19](adas_lab/__main__.py#L19) ve [arayüz:42](app.py#L42) aynı `batch` işlevini çağırır. Bu yaklaşım SRP, DRY, KISS ve YAGNI ile uyumlu. Bir olay veri tabanı, eklenti sistemi veya servis katmanı için mevcut kapsamda gerekçe yok.
- **Bağımlılık yönü:** [risk.py:5](adas_lab/risk.py#L5) ve [providers.py:10](adas_lab/providers.py#L10) ortak gözlem kontrolünü takip modülünden alıyor. Döngüsel bağımlılık yok. Aynı kontrolün CSV şema geçerliliği ile algoritma güven eşiğini birleştirmesi bağımlılığı gereksiz yere takip modülüne bağlıyor. Ortak, saf gözlem kontrolü yeterli. [Provider:13](adas_lab/providers.py#L13) gelecekteki adaptör için yapısal sözleşme. Uygulama akışında doğrudan tüketicisi bulunmuyor; CSV örneği yine işlevsel. Ek soyutlama gerekmiyor.
- **Arayüz ve orkestrasyon:** [validation.py:54](adas_lab/validation.py#L54) simülasyon saatini, takip akışını, tabloyu ve metrikleri doğrudan birleştiriyor. Bu kapsamda okunabilir. Arayüz [app.py:75](app.py#L75) koridor hesabını ve [app.py:143](app.py#L143) beklenen aralığın bitişini yeniden kuruyor. Tek kaynaktan gelen sonuçlarla bu iki tekrar azaltılabilir. `pandas` ve `numpy` çekirdekte, Streamlit ve Plotly arayüzde kullanılıyor. Pytest ve Ruff gereksiz paketler değil, fakat üretim paketinin bağımlılıkları olarak yüklenmeleri gerekmiyor.
- **Okunabilirlik ve hata teşhisi:** İsimler genel olarak açık, SI birimleri görünür. `Config`, `Observation`, `Event` ve temel işlevlerde tip ipuçları var. [validation.py:15](adas_lab/validation.py#L15) ve [validation.py:47](adas_lab/validation.py#L47) metrik türünü yalnızca `dict` olarak bildiriyor. [models.py:42](adas_lab/models.py#L42) risk seviyesini sınırlandırırken `Event.level` düz `str`. [providers.py:35](adas_lab/providers.py#L35) satır bazlı hata mesajı iyi bir örnek. Küçük yerel uygulamada her kareyi loglamak gerekmez. CLI giriş/çıkış hataları ve geçersiz ölçüm nedenlerinin ayrı kategorilerle sayılması sorun çözmeyi iyileştirir.
- **SOLID kapsamı:** Açık genişletme noktası olan adaptör sözleşmesi yeterli. Karar dallarını her nesne türü için ayrı sınıflara taşımak bugünkü iki sınıf için maliyet getirir. LSP açısından incelenebilecek bir kalıtım hiyerarşisi yok. Arayüzler küçük, ancak arayüzde kullanılan deney verisini taşıyan ortak bir sonuç tipi doğrudan bağımlılıkları azaltabilir.

## Önem derecesine göre bulgular

**Critical:** Mevcut yerel eğitim ve simülasyon kapsamında tespit edilmedi. **High**, normal deneylerin yorumunu veya uyarı doğruluğunu doğrudan etkileyen bulguyu ifade eder. **Medium**, belirli sözleşme, koşul veya işletim riskini ifade eder. **Low**, sınırlı etkili bakım ve sunum sorunlarını kapsar. Öncelikler gerçek araç kullanımına yönelik bir güvenlik sınıflandırması değildir.

| ID | Önem · Tür | Bulgu, etkisi ve kanıtı | Önerilen çözüm |
|---|---|---|---|
| H1 | High · Hata | **Tek SAFE karesi süren tehlikeyi sonlandırıyor.** [warnings.py:35](adas_lab/warnings.py#L35), [risk.py:29](adas_lab/risk.py#L29). `noisy`, seed 14 ile 3,4 s CAUTION uyarısından sonra 3,5 s'de TTC 3,010 s ile SAFE oluyor. Sonra 5,4 s'de aynı hedefe ikinci uyarı oluşuyor. Tek referans olayı için sonuç 1 TP + 1 FP. Varsayılan EMA ile 100 seed'de sekiz kez gerçekleşti. | Uyarıyı sıfırlamak için farklı bir çıkış eşiği veya arka arkaya güvenilir temiz kareler kullan. Gerçekten ayrı iki tehlikede yeniden uyarının korunduğunu da test et. |
| H2 | High · Hata | **Doğrulama girdisi geçersizken makul görünen skorlar çıkabiliyor.** [models.py:26](adas_lab/models.py#L26), [validation.py:15](adas_lab/validation.py#L15), [validation.py:54](adas_lab/validation.py#L54). Altı saniyelik deneyde 9 s uyarısı ile [8,10] s aralığı eşleştirilince TP=1. Süre −6 s ve tek FP için oran −10/dk. Ayrıca boş senaryo açık bir sözleşme hatası yerine Pandas `KeyError` veriyor. Hazır sekiz fixture geçerli girdi üretiyor. | Gözlem aralığını açık tanımla. Sonlu ve pozitif süreyi, sıralı saatleri, aralıkların sırasını ve olayların deney içindeki konumunu doğrula. Etiketsiz veri ile etiketli negatif sürüşü ayrı temsil et. |
| M1 | Medium · Hata | **MAE geçersiz mesafeleri içerebiliyor.** [validation.py:70](adas_lab/validation.py#L70), [validation.py:82](adas_lab/validation.py#L82). `dropna()` NaN ve eksik değerleri atar, sonsuzu ve negatif mesafeyi atmaz. Sonsuz ölçümle MAE gerçekten `inf` oldu. Risk motoru aynı ölçümü geçersiz sayıyor. | MAE uygunluk kuralını tanımla. Sonlu pozitif ölçüm ve sonlu, eşleşen referans kullan. Kullanılan ve dışarıda bırakılan çiftleri raporla. Düşük güvenli fakat geometrik olarak geçerli ölçümlerin dahil edilme tercihini açıkla. |
| M2 | Medium · Hata | **Takip zaman aritmetiği EMA'yı bozabiliyor.** [tracking.py:45](adas_lab/tracking.py#L45), [tracking.py:51](adas_lab/tracking.py#L51), [tracking.py:59](adas_lab/tracking.py#L59). Sözleşmeye göre kabul edilen 0 ve 1e−308 s damgalarıyla 50→1 m farkı sonsuz hız üretti. Sonraki normal ölçümlerde EMA sonsuz kaldı. Ayrı bir sınır örneğinde 0,4−0,1 s, ikili gösterim nedeniyle 0,3 s'den büyük çıktı ve iz nominal sınırda düştü. | Desteklenen çözünürlüğü belirle, türevi ve filtre sonucunu saklamadan önce sonluluk/ölçek kontrolü yap. Zaman sınırları için gerekçeli tolerans veya tam sayı zaman birimi kullan. Cooldown sınırını da test et. |
| M3 | Medium · Kapsam sınırlaması | **Risk seviyesi artışı olayın seviyesini güncellemiyor.** [warnings.py:41](adas_lab/warnings.py#L41), [models.py:52](adas_lab/models.py#L52), [README:91](README.md#L91). `approach` 3,5 s'de CAUTION olayı üretiyor, 4,8 s'de CRITICAL oluyor ve 5,5 s'de acil TTC eşiğine giriyor. Olay kaydı 3,5 s CAUTION olarak kalıyor. Bu belgelenmiş tek olay politikası. Dashboard anlık riski ayrı gösteriyor. | Tüketicilerin olay başlangıcı ile mevcut riski ayırmasını açıkça belirt. Yükseltme gerekirse aynı bölüm için ayrı durum güncellemesi tanımla, yeni algılama gibi sayma. |
| M4 | Medium · Kapsam sınırlaması | **Koridor düz ve anlık; TTC, pozitif boylamsal kapanmaya bağlı.** [risk.py:13](adas_lab/risk.py#L13), [scenarios.py:33](adas_lab/scenarios.py#L33), [validation.py:61](adas_lab/validation.py#L61). Viraj, yanal hız, nesne genişliği ve kimlik sürekliliği modellenmiyor. Sabit boylamsal mesafede yanal giriş, 6 m'den kısa olsa bile SAFE alabilir. Seçilen koridor çok geniş olduğunda komşu şerit FP verir (4 m deneyinde gözlendi). | Kapsamı görünür tut. Yanal giriş ve sınır salınımı için sentetik negatif/pozitif referanslar eklemeden algoritma kapsamı iddiasını genişletme. |
| M5 | Medium · Kapsam sınırlaması | **EMA ve kare sayısı zaman tabanına bağlı.** [tracking.py:59](adas_lab/tracking.py#L59), [warnings.py:40](adas_lab/warnings.py#L40). EMA sabit α uygular; 3 kare onayı örnekleme arttığında daha kısa sürer. Aynı frenleme senaryosu 5/10/20/40 Hz'de sırasıyla 0,90/0,50/0,30/0,20 s gecikti. Kayıp kareler sayacı sıfırlar, yeniden edinilen kısa aralık ortalama hız üretir. | Sabit örnekleme varsayımını sözleşmeye yaz. Değişken örnekleme hedeflenirse zaman sabiti tabanlı α ve süre kontrollü doğrulamayı birlikte değerlendir. |
| M6 | Medium · Teknik borç | **Sabit etiketler ve metrikler olay niteliğini sınırlı ölçüyor.** [scenarios.py:8](adas_lab/scenarios.py#L8), [scenarios.py:66](adas_lab/scenarios.py#L66), [validation.py:15](adas_lab/validation.py#L15). Etiketler çalışma sırasında algoritmadan üretilmiyor, fakat bağımsız bir anotatör veya fiziksel fayda son tarihi doğrulanmamış. Tüm pozitif pencereler 6 s'ye dek açık ve eşleşme uyarı seviyesini dikkate almıyor. Erken tek olay, sonraki eşleşmeyi bölüm kilidiyle bastırıp FP ve FN oluşturabilir. | Etiketin nedenini, son yararlı uyarı anını ve seviye kapsamını tanımla. Erken, geç ve yinelenen olayları ayrıca raporla. Çoklu seed deneyine ayardan bağımsız test seti ekle. |
| M7 | Medium · Teknik borç | **Testler bazı sonuçları sadece dolaylı doğruluyor.** [tests/test_validation.py:22](tests/test_validation.py#L22) olay sayısı ve skor aralığını kontrol ediyor. Bir pozitif senaryo tek bir yanlış zamanda uyarı verse olay sayısı beklentisi geçebilir. [tests/test_core.py:80](tests/test_core.py#L80) cooldown ve acili birlikte deniyor; sürmekte olan bölümün seviye davranışı ve zaman sınırları ayrı test edilmiyor. | Varsayılan sekiz senaryo için TP/FP/FN ve referans özelliklerini doğrudan doğrula. H1, H2, M1 ve M2 için bağımsız regresyon örnekleri yaz. |
| M8 | Medium · Hata | **CLI ve CSV giriş hataları tutarsız.** [__main__.py:14](adas_lab/__main__.py#L14), [providers.py:17](adas_lab/providers.py#L17). `--seed -1` NumPy traceback'iyle sonlandı. Yanlış başlığı olan satırsız CSV sessizce boş çıktı üretti. JSON şeması veya çıktı yazımı hataları giriş noktasında ayrıştırılmıyor. | Negatif seed ve hatalı JSON için kısa CLI mesajı ve başarısız çıkış kodu döndür. CSV başlığını satırlardan önce doğrula. Var olan çıktı dizinini tekrar kullanma politikasını açık bırak. |
| M9 | Medium · Teknik borç | **Bağımlılık kurulumu tekrarlanabilirlik ve araç güncelliği açısından sınırlı.** [requirements.txt:1](requirements.txt#L1), [pyproject.toml:5](pyproject.toml#L5), [ci.yml:12](.github/workflows/ci.yml#L12). Geniş sürüm aralıkları CI'yı ve deney paketlerini zamanla değiştirir. Kurulu `pip 25.0.1` için tarama 6 benzersiz kayıt bildirdi. `pip` proje çalışma zamanı bağımlılığı olarak tanımlanmıyor. | Kurulum aracını güncel bir sürümle yeniden tara. Deney için kullanılan sürümleri kaydet, doğrulanmış kurulum için kısıt dosyası kullan. Test ve arayüz paketlerini gerektiğinde çekirdek bağımlılıklardan ayır. |
| L1 | Low · Teknik borç | **ID ve kaynak yaşam döngüsü uzun çalışmaya uygun değil.** [tracking.py:37](adas_lab/tracking.py#L37), [warnings.py:20](adas_lab/warnings.py#L20), [providers.py:18](adas_lab/providers.py#L18). Örnek geçmişi ID başına 32 ile sınırlı fakat son zamanlar, uyarı durumları ve olay listesi birikiyor. Çağrı gelmeyen bir ID'nin geçmişi kendiliğinden silinmez. Farklı ID aynı nesneye verilirse iz yeniden ısınır, eski ID yeni nesneye verilirse süre dolana kadar eski geçmiş devreye girebilir. | Sonlu deney için mevcut yaklaşımı koru. Uzun akışa geçilirse ID yaşam döngüsünü tanımla, pasif ID ve olay geçmişi için sınır koy. |
| L2 | Low · Hata | **TTC'nin olağan dışı sayısal sonucu yanlış nedenle SAFE gösterilebilir.** [ttc.py:10](adas_lab/ttc.py#L10), [risk.py:18](adas_lab/risk.py#L18). Pozitif sonlu ama aşırı değerlerle bölüm 0'a yuvarlandı. Karar “No positive closing speed” oldu. Test girdisi fiziksel çalışma alanının çok dışında. | Desteklenen sayısal sınırları girişte doğrula. Pozitif hızla tanımsız TTC'yi “yaklaşmıyor” durumundan ayır. |
| L3 | Low · Teknik borç | **Dashboard geçersiz ayarda önceki sonuçları gizliyor, deney bağlamı indirmelere eklenmiyor.** [app.py:36](app.py#L36), [app.py:66](app.py#L66), [app.py:143](app.py#L143), [app.py:162](app.py#L162). Hatalı eşikte AppTest bir hata mesajı, sıfır işlenmemiş istisna ve sıfır metrik gördü. Düzeltince tekrar çalıştı. Geçersiz ölçüm kartı UNKNOWN iken ayrıntı CAUTION olarak görünüyor. | Son geçerli sonuçları görünür tut. UNKNOWN ile geçersiz CAUTION temsilini tek açıklamada birleştir. İndirmelerde uygulanan seed ve ayarları taşı, etiket başlığını çalıştırılan senaryodan üret. |
| L4 | Low · Geliştirme önerisi | **Girdi büyüklüğü ve yeniden işleme maliyeti.** [scenarios.py:20](adas_lab/scenarios.py#L20) programatik `hz` için üst sınır koymuyor ve kareleri bellekte üretiyor. [app.py:74](app.py#L74) ve [app.py:162](app.py#L162) kaydırmada grafik ve dışa aktarımı yeniden kuruyor. [validation.py:17](adas_lab/validation.py#L17) büyük olay listelerinde iç içe tarama yapıyor. Altı saniye ve sekiz senaryoda maliyet düşük. | Yüksek örnekleme dışarı açılırsa kare bütçesi belirle. Yalnızca ölçülen bir darboğaz oluştuğunda serileştirmeyi önbelleğe al veya pencere eşlemesini ID bazında böl. |

## Algoritmaların doğruluğu ve karar sınırları

- **Göreli hız ve EMA:** `(d_prev − d_now)/Δt` işareti doğru ve gerçek iki örnek arasındaki zamanı kullanıyor. Ego hızı bu işareti hesaplamak için gerekli değil, çünkü uzaklık zaten ego referansında. İlk türevle filtreyi başlatmak basit ve geçerli. Türev, mesafe ölçümündeki gürültüyü büyütür. Sabit aralık ve sabit ivmede EMA'nın düşük frekans gecikmesi yaklaşık `((1−α)/α)·Δt`, varsayılan ayarda 0,30 s. Bu, tek başına olay gecikmesi değildir. Onay, eşik ve referans başlangıcı da gecikmeyi değiştirir.
- **TTC ve risk:** Pozitif boylamsal boşluk ile pozitif kapanma hızı için `d/v` doğru sabit hız modelidir. Sıfır ve negatif hız, eksik veri ve sonlu olmayan girdilerde TTC tanımsız. [risk.py:15](adas_lab/risk.py#L15) tam sınırı koridora dahil eder. Deneyde araç ±1,2 m'de, yaya +1,6 m'de CAUTION alabildi; hemen dışı SAFE oldu. 3,0/1,5/0,8 s eşikleri sırasıyla CAUTION/CRITICAL/acil olarak doğrulandı. 0 ve negatif mesafeler geçersiz/uyarıya elverişsiz. Skor ayrık ve sıralı; olasılık ya da tahmini çarpışma şiddeti olarak yorumlanamaz. Yakınlık kuralı yalnızca TTC tanımlı yaklaşmada devreye giriyor.
- **Onay, cooldown ve acil uyarı:** Geçerli ve uygun ardışık kareler sayılır. Geçersiz ve uygunsuz kare sayacı sıfırlar. Cooldown son olaydan ölçülüyor, başka bir olayın yayımlanmasını sınırlıyor. Acil koşul, bölüm aktif değilse onay ve cooldown'u atlar; aktif bölümde yeni olay çıkmaz. Bu davranış mevcut README ile uyumlu. Gürültüyle bölümün bir karede kapanması ayrı bir kusur.
- **Veri kaybı ve iz süresi:** Eksik kare SAFE sayılmıyor. Geçerli gözlem geri gelene kadar ekstrapolasyona dayalı yeni uyarı da üretilmiyor. Varsayılan dropout gözlemleri 3,1–3,6 s'de yok. 3,0→3,7 s arası 0,7 s olduğu için takip geçmişi varsayılan 0,8 s sınırında kalıyor. Uyarı 3,9 s'de çıkıyor. 0,3 s timeout ile ilk dönüş karesi yeniden ısınma ve uyarı 4,0 s. Takip saati son kabul edilen gözlemi, uyarı saati son geçerli risk kararını kullanır. Geçersiz risk ile iz kaybını aynı durum olarak yorumlamamak gerekir.
- **Olay metrikleri:** Geçerli veri için zaman sıralı, ID bazlı ve bire bir eşleme doğru uygulanmış. En erken biten uygun pencereyi seçiyor ve iki ucu dahil ediyor. TP eşleşen, FP eşleşmeyen uyarı, FN eşleşmeyen etiket. `TP/(TP+FP)`, `TP/(TP+FN)`, `2TP/(2TP+FP+FN)` ve `60·FP/süre` formülleri doğru. Tanımsız oranlar boş/null. Delay, yalnızca eşleşen olayların pencere başlangıcına göre ortalaması; olay yaşanma anına göre gecikme veya kaçırma bedeli içermez. MAE bir ölçüm hata metriğidir ve filtre ile uyarı kalitesini doğrudan ölçmez.

## Çalıştırılan kontroller

| Kontrol | Gözlenen sonuç |
|---|---|
| `.venv/bin/python -m pytest -q` | **24 geçti**, 1,88 s. Testler parametrik TTC, takip, EMA, uyarı, CSV, CLI ve Streamlit AppTest içeriyor. |
| `.venv/bin/ruff check .` ve `ruff format --check .` | İkisi geçti. Ruff 0.17.8, 17 Python dosyası biçim denetiminden geçti. |
| `.venv/bin/python -m pip check` | Bağımlılık uyuşmazlığı yok. Araç cache dizinine yazamadığına dair uyarı verdi. |
| GitHub Actions | İncelenen commit için `verify (3.11)` ve `verify (3.12)` başarılı. Push ve PR tetikleyicileri, salt okunur izin, Ruff ve pytest var. [Doğrulanan çalışma](https://github.com/tugceozkaraaslan/adas-risk-validation-lab/actions/runs/50682688040) |
| CLI varsayılan ve `configs/early.json` | Her ikisi çalıştı. Özet ve kare çıktıları CSV/JSON, deney parametreleri ayrı JSON. |
| Streamlit AppTest | Mevcut etkileşim testi geçti. Ek kontrolde geçersiz TTC eşiği için hata mesajı ve düzeltme sonrası çalışma gözlendi. |
| `pip-audit 2.10.1`, kurulu sanal ortam | Çıkış 1. Tek paket `pip 25.0.1` için 12 satır ve 6 benzersiz danışma kimliği. Taranan diğer kurulu paketler için eşleşme bildirilmedi. |
| Denetim ortamı | Python 3.12.14, NumPy 2.5.5, Pandas 2.3.3, Streamlit 1.68.0 ve Plotly 6.9.0. Python 3.11 bu makinede ayrıca çalıştırılmadı, CI sonucu yukarıda. |

Tarama kimlikleri `PYSEC-2026-1795`, `PYSEC-2026-1796`, `PYSEC-2026-2875`, `PYSEC-2026-2876`, `PYSEC-2026-196` ve `PYSEC-2026-3721`. Veritabanının bildirdiği en yüksek düzeltme eşiği pip 26.2.0. Tarama kurulu paketlerle sınırlı. Farklı çözümlenen paket sürümleri ve barındırma altyapısı ayrıca değerlendirilmelidir.

### Kapsam ve eksik testler

Coverage.py 7.18.0 ile normal pytest paketi ve ayrıca varsayılan CLI komutu, `adas_lab/*.py` ve `app.py` için birlikte ölçüldü. Elle yapılan sınır deneyleri bu kapsama dahil edilmedi.

| Ölçüm | Sonuç |
|---|---:|
| Çalıştırılan ifade | 374/388 · **%96,39** |
| Çalıştırılan dal | 94/104 · **%90,38** |
| Birleşik | 468/492 · **%95,12** |
| En düşük modüller, birleşik | config %83, providers %83, tracking %91 |
| Diğerleri, birleşik | app %95, warnings/scenarios %96, CLI %97, models/risk/TTC/validation %100 |

Yüksek kapsam, çalıştırılan her davranışın doğruluğunun sınandığını göstermez. Mevcut testler yalnız olumlu yola odaklanmıyor. NaN, sonsuz, negatif mesafe, sıfır/negatif hız, düşük güven, kayıp ölçüm, farklı ID ve yinelenen/ters zaman kontrolleri var. Başlıca eksikler şu sırada ele alınmalı:

1. Varsayılan senaryoların beklenen **eşleşmelerini** ve uyarının kalıcı bir tehlikede tekrarlanmamasını test et. Eşik çevresinde aralıklı gürültü ve kısa güven düşüşleri dahil olsun.
2. Zaman damgasında negatif değer, çok küçük pozitif fark, tam expiry/cooldown sınırı; ID uyuşmazlığı, yeniden atanması ve uzunca kayıptan sonra geri dönüş. WarningManager giriş hatasının durumu değiştirmediği de kontrol edilmeli. Şu an [warnings.py:26](adas_lab/warnings.py#L26) zaman kontrolünden önce state ekliyor.
3. Eşleşmede aynı ID için çakışan pencereler, tam başlangıç/bitiş, sırasız giriş, hatalı süre ve deney dışı olay. MAE için birden fazla ölçümle bağımsız sayısal beklenti ve dışlanan geçersiz değerler.
4. Bozuk CSV başlığı/satırı, JSON ayar hataları ve çıktı hatası. UI'da form hatası, tekrar deney ve dışa aktarılan seed/parametre bağlamı. Mevcut AppTest bir Python etkileşim testi, gerçek tarayıcı görsel regresyon testi yapılmadı.

## Deney sonuçları

Varsayılan ayarlar, seed 42, 8 senaryo × 61 kare. Her pozitif senaryoda listedeki tek uyarı referans penceresine eşleşti. Negatif senaryolarda precision/recall/F1 tanımsız.

| Senaryo | Uyarı zamanı (s) | TP/FP/FN | Gecikme (s) | Mesafe MAE (m) |
|---|---:|---|---:|---:|
| approach | 3,50 | 1/0/0 | 0,25 | 0 |
| braking | 4,40 | 1/0/0 | 0,50 | 0 |
| adjacent | — | 0/0/0 | — | 0 |
| receding | — | 0/0/0 | — | 0 |
| pedestrian | 3,60 | 1/0/0 | 0,20 | 0 |
| following | — | 0/0/0 | — | 0 |
| dropout | 3,90 | 1/0/0 | 0,65 | 0 |
| noisy | 3,30 | 1/0/0 | 0,05 | 0,118928 |

Havuzlanmış precision/recall/F1 **1,0/1,0/1,0** ve yanlış alarm oranı **0/dk**. Bu sayılar ve gecikmeler README ile eşleşiyor. Aynı ortamda iki bağımsız çalıştırmada, ölçülen latency dışındaki kareler, olaylar ve metrikler eşitti. Bu kontrol farklı bağımlılık sürümleri arasında bire bir sonuç garantisi vermez.

| Parametre değişikliği, seed 42 | Havuzlanmış TP/FP/FN | Gözlem |
|---|---|---|
| α=1, filtre yok | 5/1/0 | Gürültülü senaryoda 5,2 s'de ek uyarı. |
| `early.json`, caution=4 s ve onay=2 | 2/3/3 | Approach, dropout ve noisy 2,4 s'de etiket öncesi uyardı; penceredeki eşleşmeler eksik kaldı. |
| Expiry=0,3 s | 5/0/0 | Dropout gecikmesi 0,75 s oldu. |
| Minimum güven=0,96 | 0/0/5 | Senaryoların güveni 0,95 olduğundan tüm pozitifler kaçtı. |
| Koridor yarı genişliği=4 m | 5/1/0 | Adjacent 3,5 s'de yanlış uyardı. |
| Onay=5 kare | 5/0/0 | Bu seed'de beş uyarı da 0,2 s gecikti. |

Yalnız `noisy` için seed 0–99 tarandı. Varsayılan α=0,25 ile **100 TP, 8 FP, 0 FN**. α=1 ile **100 TP, 82 FP, 0 FN**. Ortalama senaryo mesafe MAE'si her ikisinde 0,1412 m; gerçek 8 m/s kapanma hızına göre ortalama hız MAE'si sırasıyla 0,440 ve 1,981 m/s. Fiziksel hareket ve etiketler seed'ler arasında aynı, değişen etken ölçüm gürültüsü. Bu nedenle tarama sadece bu gürültü modeline duyarlılığı gösterir.

## Güvenlik, performans ve dokümantasyon

- **Güvenlik:** CLI yerel dosya okur ve kullanıcının seçtiği dizine sabit isimlerle yazar. Mevcut dosyalar aynı isimdeyse üzerine yazılır. Üründe dosya yükleme, ağdan deney girdisi, dinamik kod çalıştırma, API anahtarı ve araç kontrolü yok. İncelenen giriş noktalarında kod çalıştırma ya da uzaktan çağrı kaynaklı bir açık saptanmadı. Dışa açık deployment, kimlik doğrulama veya üçüncü taraf paketlerin kusursuzluğu bu kapsamda doğrulanmadı. Pip taraması kurulum ortamına ilişkin ayrı bir bulgu.
- **Performans:** [validation.py:60](adas_lab/validation.py#L60) `perf_counter_ns` ile takip, risk ve uyarı işlemlerini kare başına ölçüyor; veri üretimi, görselleştirme, eşleme ve dışa aktarım bu sürelere dahil değil. Yüksüz kontrollü bir donanım testi yapılmadı. İlk denetim CLI koşusunda frenleme ortalaması **4,24 µs**, p95 **7,50 µs**, README'de daha önce ölçülen değerler **3,94 / 5,40 µs**. Aynı 488 karelik deneyin art arda 15 çalıştırmasında medyan süre **15,28 ms** (14,03–16,71 ms); frenleme p95 değerlerinin medyanı **5,07 µs** (4,82–25,12 µs). Kare başı 61 örnek ve başlatma/işletim sistemi gürültüsü ile p95 oynak. Gerçek zaman garantisi veya uçtan uca gecikme ölçümü çıkarılamaz.
- **README:** Kurulum akışı, terminal komutları, formüller, gösterge paneli ve örnek sonuçlar kaynakla uyumlu. Prototip sınırlarını ve sentetik sonuçların alan doğruluğu taşımadığını açıkça belirtiyor. Yakın mesafe kuralının pozitif kapanma önkoşulu ve EMA'nın örnekleme frekansına bağlılığı daha açık yazılabilir. Kaynak konumu ile bağımlılık sürümleri deney çıktısında yok.
- **Mimari ve veri belgeleri:** [architecture.md:5](docs/architecture.md#L5) zaman ve referans ayrımını, [data.md:9](docs/data.md#L9) SI alanlarını ve ID sözleşmesini doğru açıklıyor. [data.md:42](docs/data.md#L42) kayıp zaman dilimlerinin CSV'de dışarıdan kurulmasını açıkça belirtiyor. YOLO/OpenCV bölümü ölçüm geometrisi ve kalibrasyon gereğini doğru konumlandırıyor. CSV ada göre alan okuyor, replay'de referans etiketi yok, bu yüzden bu örnek için precision/recall üretilmemesi doğru. [CI](.github/workflows/ci.yml) temiz kurulum ve kaynak checkout üzerinden deniyor. MIT lisansı ve yerel çıktı/önbellekleri dışarıda bırakan .gitignore mevcut. Paket dağıtımı, Windows/macOS ve canlı sensör entegrasyonu ayrıca denenmedi.

## Önceliklendirilmiş iyileştirme planı

| Öncelik | İş | Kabul ölçütü |
|---|---|---|
| P1 | Süren bölüm için risk çıkış kuralı (H1). | Seed 14'te aynı tehlikeye iki olay çıkmaz; ayrı tehlikede yeniden uyarı, cooldown ve acil davranış korunur. Sekiz varsayılan fixture tekrar ölçülür. |
| P1 | Değerlendirme sözleşmesini ve mesafe MAE filtresini düzelt (H2, M1). | Deney dışı olay/hatalı aralık ve süre açıkça reddedilir, boş ve etiketsiz durumlar tanımlanır, geçersiz mesafe metriği bozmaz. |
| P2 | Zaman/nümerik sınırları ile CLI/CSV hata mesajlarını sıkılaştır (M2, M8, L2). | Normal örnekler korunur. Küçük aralık, sınırdaki expiry/cooldown, bozuk başlık ve negatif seed için regresyon testleri geçer. |
| P2 | Sonuç doğrulamasını güçlendir ve deney bağlamını kaydet (M5–M7, L3). | Testler olay sayısı yanında TP/FP/FN ve süreyi de doğrular. Seed, ayar ve sürümler çıktıdan anlaşılır. 10 Hz dışındaki davranış belgelenir. |
| P2 | Kurulum araçlarını güncelle, sürümleri izlenebilir kıl (M9). | Temiz kurulum ve bağımlılık taraması yeniden çalışır; CI kullanılan sürümleri raporlar. |
| P3 | Daha geniş deneyler gerektiğinde koridor ve ID yaşam döngüsü kapsamını yeniden değerlendir (M3–M4, L1, L4). | Yeni değerlendirme hedefi ve etiket kuralları ölçülebilir şekilde tanımlanmadan çalışma zamanı karmaşıklığı eklenmez. |
