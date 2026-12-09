# Render ile canlı yayın ve CI/CD

Bu kurulum GitHub'daki `BahaBadem/alumni` deposunun `main` dalını kullanır.
Render, GitHub Actions kontrolleri başarılı olan push'ları otomatik yayınlar.
Bilgisayardaki proje yolu `alumni2/alumni` olsa da GitHub deposunun kökünde
`manage.py` bulunduğu için Render **Root Directory alanı boş bırakılır**.

## 1. PostgreSQL veritabanı

Render Dashboard → New → Postgres:

| Alan | Değer |
| --- | --- |
| Name | `alumni-db` |
| Region | Web servisiyle aynı bölge; örneğin Frankfurt |
| Plan | Free |

Oluşturulduktan sonra **Internal Database URL** değeri web servisinin
`DATABASE_URL` ortam değişkenine eklenir. Bağlantı adresi parola içerir;
kaynak koduna, README'ye veya sohbet mesajına yazılmaz.

Ücretsiz Render PostgreSQL veritabanı oluşturulduktan 30 gün sonra sona erer.
Bu yapılandırma kısa süreli demo içindir. Süre dolmadan veritabanını yedekleyin
veya başka bir kalıcı veritabanına geçin.

## 2. Web servisi

Render Dashboard → New → Web Service → Git Provider üzerinden depoyu bağlayın.
Public Git Repository URL yöntemi otomatik yayın özelliğini desteklemez.

| Alan | Değer |
| --- | --- |
| Repository | `BahaBadem/alumni` |
| Name | `alumni-portal` veya kullanılabilir başka bir ad |
| Language / Runtime | Python 3 (Docker seçilmez) |
| Branch | `main` |
| Region | PostgreSQL ile aynı; örneğin Frankfurt |
| Root Directory | Boş |
| Build Command | `bash build.sh` |
| Start Command | `bash start.sh` |
| Instance Type | Free |
| Health Check Path | `/api/health/` |

Python sürümü `.python-version` dosyasından alınır. `build.sh` bağımlılıkları
kurar ve CSS, JavaScript ve yönetim paneli statik dosyalarını toplar.
`start.sh` migration'ları uygular, ardından Gunicorn'u Render'ın `$PORT`
portunda başlatır. Ücretsiz planda ayrı pre-deploy komutu bulunmadığı için
migration başlangıçta uygulanır. Otomatik seed veya veri temizleme çalışmaz.
Canlı veritabanı migration'larında eski sürümle uyumlu değişiklikler kullanın;
uygulamayı geri almak veritabanı şemasını geri almaz.

## 3. Ortam değişkenleri

Web Service → Environment alanına şu değerleri ekleyin:

| Anahtar | Değer |
| --- | --- |
| `DEBUG` | `False` |
| `SECRET_KEY` | Render'ın Generate özelliğiyle üretilen yeni gizli değer |
| `DATABASE_URL` | PostgreSQL servisinin Internal Database URL değeri |
| `DJANGO_LOAD_DOTENV` | `False` |
| `MAILTRAP_ENABLED` | İlk kurulum için `False` |
| `CLOUDINARY_ENABLED` | İlk kurulum için `False`; fotoğraf servisi ayrıca bağlanır |

`RENDER` ve `RENDER_EXTERNAL_HOSTNAME`, Render tarafından otomatik sağlanır.
Onrender alan adı, CSRF origin'i ve `PUBLIC_SITE_URL` bu addan türetilir.
Özel alan adı eklendiğinde `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` ve
`PUBLIC_SITE_URL` ayrıca güncellenmelidir. `ALLOWED_HOSTS` için `*` kullanmayın.

`.env` dosyasını GitHub'a yüklemeyin. Cloudinary etkinleştirildiğinde
`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` ve `CLOUDINARY_API_SECRET`
Render Environment'a eklenir; fotoğraflar bu serviste kalıcı saklanır.
Mevcut Mailtrap bağlantısı Sandbox içindir: e-postaları gerçek alıcılara iletmez.
Gerçek kullanıcılara parola sıfırlama e-postası için gerçek gönderim entegrasyonu gerekir.

`MAILTRAP_ENABLED=False` olduğunda canlı ortamda hiçbir e-posta backend'i tanımlanmaz;
bildirim servisleri gönderim yapmaz. `check --deploy` bu durumda `mail.W001`
uyarısı gösterebilir. Bu, demoda e-postanın kapalı olduğunu belirtir; yayın engelleyen
`mail.E001` hatası değildir. Yerel geliştirmede konsol backend'i kullanılmaya devam eder.

## 4. İlk yayın ve otomatik güncelleme

1. Bu dosyaları ve ayar değişikliklerini commit edip `main` dalına push edin.
2. GitHub → Actions → **Alumni CI** akışının başarılı olduğunu kontrol edin.
3. PostgreSQL bağlantısı ve ortam değişkenleri tamamlandığında ilk deploy'u yapın.
4. Render → Settings → Build & Deploy → Auto-Deploy → **After CI Checks Pass** seçin.

Sonraki her `main` push'unda GitHub Actions geçici PostgreSQL üzerinde Django
kontrollerini, migration kontrolünü, tüm test modüllerini ve üretim statik dosya
derlemesini çalıştırır. Tüm kontroller başarılı olursa Render yeni sürümü yayınlar.
CI, canlı veritabanı parolasını veya Render API anahtarını kullanmaz.

## 5. Yayın sonrası kontrol

- `/api/health/` adresi `200` ve `status: ok` döndürmeli.
- Ana sayfa ve `/login/` açılmalı; CSS ve JavaScript dosyaları yüklenmeli.
- Kayıt, giriş ve yönetim paneli gerçek HTTPS adresinde denenmeli.
- İkinci deploy'dan sonra aynı kullanıcı hesabıyla giriş yapılabilmeli.

Yerel SQLite verileri canlı veritabanına otomatik taşınmaz. Yönetici hesabı ve
gerekiyorsa demo içerikleri yeni PostgreSQL üzerinde ayrıca hazırlanır.
Ücretsiz web servisinde Dashboard Shell ve SSH olmadığı için bu işlemler,
yerelde veritabanının **External Database URL** bağlantısı kullanılarak yapılabilir.
Bu bağlantı yalnızca geçici ortam ayarı olarak kullanılmalı ve test komutlarına verilmemelidir.

Ücretsiz web servisi 15 dakika trafik almazsa uyur; sonraki istekte açılış gecikebilir.
Render'ın yerel dosya sistemi kalıcı değildir; kullanıcı verileri PostgreSQL'de,
yüklenen profil fotoğrafları Cloudinary'de tutulmalıdır.

Resmî kaynaklar:

- [Render Django kurulumu](https://render.com/docs/deploy-django)
- [Render otomatik yayın](https://render.com/docs/deploys)
- [Ücretsiz plan sınırları](https://render.com/docs/free)
