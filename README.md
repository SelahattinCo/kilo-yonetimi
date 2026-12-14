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

## Ayarlar

| Dosya | Ne için |
|---|---|
| `site.toml` | Mod, adresler, mağaza ve akıllı bağlantılar, şirket bilgileri, analitik, başlık çeşitleri |
| `src/content/sss.toml` | Sıkça sorulan sorular ve onay durumları |
| `src/templates/` | Sayfa şablonları (Jinja2) |
| `src/assets/css/site.css` | Tasarım; derlemede her sayfaya gömülür |
| `src/assets/js/head.js` | Sayfa çizilmeden önce çalışan küçük betik (cihaz ve inceleme modu) |
| `src/assets/js/site.js` | İndirme bağlantıları, yapışkan buton, paylaşım, `/basla/` yönlendirmesi |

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

## Lisanslar ve markalar

- Noto Sans ve Noto Sans Display yazı tipleri SIL Open Font License 1.1 ile dağıtılır (`src/assets/fonts/OFL.txt`).
- App Store rozeti Apple'ın, Google Play rozeti Google'ın resmî rozet araçlarından alınmıştır; kullanım kurallarına tabidir.
- Albert ve Albert Health adları ile logoları Albert Sağlık Hizmetleri ve Ticaret A.Ş.'ye aittir.
