# Albert Kilo Yönetimi Programı · tanıtım sitesi

Albert Health uygulamasındaki ücretsiz Kilo Yönetimi Programı'nın tanıtım ve indirme sitesi. Statik HTML üretilir; sunucu, veritabanı ya da form yoktur.

**Önizleme:** https://selahattinco.github.io/kilo-yonetimi/
**İnceleme modu:** adresin sonuna `?inceleme=1` ekleyin (onay bekleyen metinler sarı çerçeveyle görünür).

> Bu adres yayın öncesi önizlemedir: arama motorlarına kapalıdır (noindex) ve üstte önizleme şeridi vardır. Asıl yayın adresi `albert.health` altında olacaktır.

## Sayfalar

| Adres | İçerik |
|---|---|
| `/` | Ana sayfa: ilk ekran, kimler için, uygulama özellikleri, doktorla paylaşım, üç adım, veriler, SSS, son çağrı |
| `/doktorlar-icin/` | Hekimler için: hastaya bağlantı ya da QR ile yönlendirme |
| `/program-hakkinda/` | Program hakkında tek kaynak sayfa (kim geliştiriyor, ne yapar, ne yapmaz, veriler) |
| `/basla/` | QR ve paylaşım bağlantılarının açıldığı sayfa: telefonda uygulamaya ya da mağazaya yönlendirir (noindex) |
| `/v/m3/`, `/v/m4/` | Reklam testleri için başlık çeşitleri (noindex, kanonik adres ana sayfa) |

## Derleme

Python 3.11 veya üstü gerekir.

```bash
pip install -r requirements.txt
python build.py                      # site.toml'daki moda göre _site/ üretir
python -m http.server -d _site 8000  # yerelde açmak için
```

`build.py` derlemeden sonra her sayfayı denetler ve sorun bulursa hata koduyla çıkar; GitHub Actions bu durumda yayın yapmaz. Denetlenenler:

- Dil rehberindeki yasaklı ifadeler: ilaç adları ve grupları, uygulama şekli ve doz, damgalayıcı dil, sonuç vaatleri, "Albert doktor sağlıyor" izlenimi, yer tutucular
- Her sayfada tek `h1`, başlık ve meta açıklama uzunlukları, önizlemede `noindex`
- Görsellerde `alt`, `width`, `height`; kırık iç bağlantılar; boş `#` bağlantılar

Depoya girmemesi gereken ek terimler için kök dizine `.yasakli-terimler` dosyası eklenebilir (her satıra bir düzenli ifade; `.gitignore` içindedir).

## Ekip incelemesi (yorumlu kopya)

Ekip sitenin üzerine doğrudan yorum bırakabilsin diye sitenin bir inceleme kopyası claude.ai'de, kuruluşa açık bir sayfa olarak yayımlanır. Yorumları claude.ai saklar; ekip üyeleri kuruluş hesaplarıyla yorum yazar, yanıtlar ve kapatır.

```bash
python build.py --review   # _review/ klasörüne inceleme kopyasını üretir
```

İnceleme kopyasının yayındaki siteden farkları:

- Üstte ekip şeridi var: bütün sayfalar (başlık testleri ve 404 dahil), sayfanın amacı, onay bekleyen metin varsa onları gösterip gizleyen anahtar ve sayfanın arama ve paylaşım metinleri.
- Onay bekleyen metinler varsayılan olarak görünür.
- Sağ alttaki **Yorum bırak** düğmesi sayfada tıklanan öğeye yorum kutusu açar. Kartlar, adımlar, SSS maddeleri gibi bloklar tek parça yorum hedefidir. Metin seçince çıkan **Yorum yap** düğmesi claude.ai'nin kendisinindir.
- Yorum kutusu açılınca claude.ai yorum moduna geçer ve bu modda bağlantılar çalışmaz; sağ üstteki yorum simgesiyle moddan çıkılır.
- `/basla/` sayfası telefonda mağazaya yönlendirmez, paylaş düğmesi doğrudan WhatsApp bağlantısını açar.
- İçerik güvenliği politikası (CSP) yoktur, iç bağlantılar `index.html` dosyalarına gider (claude.ai'nin sayfayı çalıştırabilmesi için).

Metinler değişince `python build.py --review` yeniden çalıştırılır ve `_review/` içindeki değişen dosyalar aynı claude.ai sayfasına yeniden yayımlanır; yorumlar yerinde kalır. Sayfanın yapısı çok değişirse eski yorumların işaretleri kayabilir.

## Ayarlar

| Dosya | Ne için |
|---|---|
| `site.toml` | Mod, adresler, mağaza ve akıllı bağlantılar, şirket bilgileri, sertifikalar, Bakanlık kaydı, analitik, başlık çeşitleri |
| `src/content/sss.toml` | Sıkça sorulan sorular ve onay durumları |
| `src/templates/` | Sayfa şablonları (Jinja2) |
| `src/assets/css/site.css` | Tasarım; derlemede her sayfaya gömülür |
| `src/assets/js/head.js` | Sayfa çizilmeden önce çalışan küçük betik (cihaz ve inceleme modu) |
| `src/assets/js/site.js` | İndirme bağlantıları, yapışkan buton, paylaşım, `/basla/` yönlendirmesi |

Sertifikaların gözetim tarihi (`valid_until`) geçince derleme durur; gözetim denetiminin sonucu teyit edilip yenilenen belgedeki tarih yazılınca yayın yeniden açılır.

## Onay bekleyen metinler

Şablonlarda `onay(...)` ile işaretlenen her metin bir notla birlikte durur (ör. "Hukuk onayı · ifade").

- **Önizleme** (`mode = "preview"`): metin HTML'de gizlidir; `?inceleme=1` ile notuyla birlikte görünür.
- **Yayın** (`mode = "production"`): metin HTML'e hiç yazılmaz. Onaylanan metnin `onay(...)` sarmalı kaldırılınca yayına girer.

SSS'de aynı işi `sss.toml` içindeki `onay` alanı görür; onay bekleyen sorular yapılandırılmış veriye (FAQPage) de eklenmez.

## İndirme bağlantıları ve ölçüm

- Telefonda bütün butonlar akıllı bağlantıya (`links.smart_link`) gider: uygulama yüklüyse açar, değilse mağazaya götürür.
- Masaüstünde QR kodu ve doğrudan mağaza rozetleri gösterilir. QR kodlar derlemede üretilir ve `/basla/?k=<kaynak>` adresini açar.
- Sayfa adresindeki `utm_*` ve `k` parametreleri indirme bağlantılarına taşınır (`~channel`, `~campaign`, `~feature`). Tarayıcıda hiçbir şey saklanmaz.
- Tıklamalar `window.dataLayer` dizisine olay olarak yazılır (`cta_store_click`, `share_click`, `faq_open`, `basla_redirect`). Bir analitik aracı bağlanmadıkça hiçbir yere gönderilmez.
- `analytics.enabled = true` yapılırsa çerez bildirimi çıkar; analitik betiği yalnızca "Kabul et" seçilince yüklenir.

## Yayına alma (albert.health)

1. `site.toml` içinde `mode = "production"` ve `site_url` değerini yayın adresi yapın.
2. Onaylanan metinlerin `onay(...)` sarmallarını kaldırın; onaylanmayanlar zaten yayına girmez.
3. `python build.py` ile derleyin ve `_site/` klasörünü yayınlayın.
4. Sağlık verisi işlenmese de sitenin Türkiye'deki altyapıda barındırılması ve KVKK açısından gözden geçirilmesi önerilir.

## Görseller

Uygulama ekranları, hekim paneli görüntüsü, paylaşım görseli ve simgeler `tools/render.py` ile (Google Chrome, `cwebp`, `ffmpeg`) üretilip `src/assets/img/` altına eklenmiştir; CI bunları yeniden üretmez. Ekran kaynakları tasarım kitaplığındadır ve bu depoda yer almaz. Ekranlardaki bütün veriler örnektir.

Ana sayfadaki "Uygulamada neler var?" bölümü, tanıtım videosunun sahne dilini sitede yeniden kurar; videonun kendisi kullanılmaz (kapanış kartında sponsor web adresi ve onay kodu var). Beş sahne vardır: Ölçümler, Hatırlatma, Öğün, Hareket, Haftalık. Her sahnede telefon çerçevesindeki gerçek ekranlar sırayla değişir; bir sonraki ekrandan önce dokunulan yerde bir halka belirir, öğün sahnesinde fotoğraf ışığı yanar. Başlık ve cümle 24 px yukarıdan kayarak gelir, soldaki lacivert şeridin katmanları sahneye göre değişir. Süreler ve eğriler Albert Hareket Kiti'nden alınır: giriş 600 ms, ekran geçişi 500 ms, şerit 1200 ms, dokunma halkası 900 ms.

Oynatıcı bölüm görünmüyorken durur. Klavye odağı ya da fare sekmelerin üstündeyken sahne biter ama sıradakine geçilmez. Duraklat düğmesiyle durdurulabilir; duraklatılmışken seçilen sahne bir kez oynar. "Hareketi azalt" tercihinde kendiliğinden ilerlemez, halka ve ışık gösterilmez. JS yoksa beş sahne düz liste olarak görünür.

Sahneler, adımları ve dokunma noktaları `index.html` içindeki `scenes` listesindedir. `tap` dokunulan yeri ekranın yüzdesi olarak verir: [soldan, üstten]. Yeni ekran önce `tools/render.py` ile üretilir. Görüntü olarak alınmış ekranlar `tools/captures/` altından eklenir (`python3 tools/render.py captures:ekran-adi`). Ölçümler listesi ve aktivite seçimi ekranları tanıtım videosunun ekran klasöründen görüntü olarak alınır; kilo girişi ve koşu kaydı ekran tuvalindeki kaynaklarından üretilir (`tools/screens/`). Hekim paneli tek başına `python3 tools/render.py screens:hekim-paneli` ile üretilir.

Ekranlardaki örnek veriler tek bir kullanıcıya göre tutarlıdır; bir ekranı değiştirirken bunlara uyun. Ekranlardaki "bugün" 17 Kasım 2026 (salı). Boy 165 cm. Haftada bir, sabah tartılıyor: 19 Mayıs'ta 96,6 kg, 10 Kasım'da 89,9 kg, bugün 89,6 kg (VKİ 33, bel çevresi 102 cm). Kalori uygulamadaki gibi MET × kilo × saat ile hesaplanır (yürüyüş 3,5, koşu 9,8; kilo 90). Kilo grafiğinde 6 aylık görünüm seçilidir ve eksen 87–99 kg aralığına yaklaştırılmıştır; uygulamanın tasarımında eksen 0'dan başlar ve bu aralıktaki bir değişim düz çizgi gibi görünür. Hekim panelinde hafta sayacı gösterilmez; "Takip gerekli" etiketi kayıt düzeni %70'in altında olan hastalardadır.

İlaç hatırlatıcısı ya da ilaç adı, sponsor etiketi, hafta sayacı ("Hafta 1/16", "Hafta 1/48"), cihaz markaları, sesli asistan, tele sağlık, "beslenme planı" sorusu ve ölçüm yorumu içeren ekranlar sitede kullanılmaz.

Sayfanın geri kalanında bölüm başlıkları ve kartlar kaydırınca yerine kayarak gelir (`data-reveal`, 120 ms kademe). İlk ekrandaki iki kart 4 saniyelik döngüyle 6 px süzülür. İkisi de "hareketi azalt" tercihinde kapalıdır.

## Lisanslar ve markalar

- Noto Sans ve Noto Sans Display yazı tipleri SIL Open Font License 1.1 ile dağıtılır (`src/assets/fonts/OFL.txt`).
- App Store rozeti Apple'ın, Google Play rozeti Google'ın resmî rozet araçlarından alınmıştır; kullanım kurallarına tabidir.
- Albert ve Albert Health adları ile logoları Albert Sağlık Hizmetleri ve Ticaret A.Ş.'ye aittir.
