# 🎓 Alumni Portal (Alumni Management System)

[![Python Version](https://img.shields.io/badge/Python-3.12%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Django Version](https://img.shields.io/badge/Django-6.1%2B-092E20.svg?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Database](https://img.shields.io/badge/Database-SQLite3%20%7C%20PostgreSQL%2016-003B57.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Container-Docker%20%26%20Compose-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)
[![API Spec](https://img.shields.io/badge/OpenAPI-3.0.0-85EA2D.svg?logo=openapi-initiative&logoColor=black)](./swagger.json)
[![DDD Spec](https://img.shields.io/badge/Architecture-Domain--Driven%20Design%20(DDD)-7c3aed.svg)](./ddd.md)
[![Tests](https://img.shields.io/badge/Tests-Passing%20(217%2F217)-brightgreen.svg)](#-test-ve-kalite-güvencesi)

> **Web Programlama (Web Programming)** dersi kapsamında geliştirilen; mezunlar, öğrenciler ve üniversite yönetimi arasında köprü kurmayı hedefleyen modern, modüler, veritabanı destekli ve yüksek standartlı bir **Mezun Yönetim Portalı** (Alumni Management Platform).

---

## 📌 İçindekiler

- [📖 Proje Hakkında ve Vizyon](#-proje-hakkında-ve-vizyon)
- [Marka ve Arayüz Rehberleri](#marka-ve-arayüz-rehberleri)
- [Auth (Kimlik Doğrulama ve Yetkilendirme)](#auth-kimlik-doğrulama-ve-yetkilendirme)
  - [Kayıt ve Hesap Yönetimi](#kayıt-ve-hesap-yönetimi)
  - [Yönetim Paneli](#yönetim-paneli)
  - [Kullanıcıya Özel Sayfalar](#kullanıcıya-özel-sayfalar)
  - [Rollere Göre Dinamik Navigasyon](#rollere-göre-dinamik-navigasyon)
  - [Auth Middleware](#auth-middleware)
  - [Auth Kaynakları ve Testleri](#auth-kaynakları-ve-testleri)
- [🏛️ Mimari Tasarım: Django MVT'den Temiz MVC'ye](#-mimari-tasarım-django-mvtden-temiz-mvcyeye)
  - [Sorumlulukların Ayrımı (Separation of Concerns - SoC)](#sorumlulukların-ayrımı-separation-of-concerns---soc)
  - [Katmanlı Mimari Şeması](#katmanlı-mimari-şeması)
- [📂 Proje Dizin Yapısı](#-proje-dizin-yapısı)
- [🛠️ Teknoloji Yığını](#️-teknoloji-yığını)
- [✨ Temel Özellikler](#-temel-özellikler)
  - [İş İlanı Alan Kuralları](#iş-ilanı-alan-kuralları)
- [🚦 Gerçekleştirilen Rotalar ve API Kataloğu](#-gerçekleştirilen-rotalar-ve-api-kataloğu)
  - [Web Kullanıcı Arayüzü Rotaları](#-web-kullanıcı-arayüzü-rotaları)
  - [REST API Uç Noktaları](#-rest-api-uç-noktaları)
- [🌱 Database Factory ve Idempotent Seeder Mimarisi](#-database-factory-ve-idempotent-seeder-mimarisi)
- [🐳 Docker ve Konteynerizasyon Altyapısı](#-docker-ve-konteynerizasyon-altyapısı)
- [🔐 Ortam Değişkenleri ve Güvenlik Önlemleri](#-ortam-değişkenleri-ve-güvenlik-önlemleri)
- [📐 Domain-Driven Database Design (`ddd.md`) Sözleşmesi](#-domain-driven-database-design-dddmd-sözleşmesi)
- [📄 Swagger / OpenAPI 3.0 Dokümantasyonu](#-swagger--openapi-30-dokümantasyonu)
- [💻 Yerel Kurulum ve Çalıştırma (Local Development)](#-yerel-kurulum-ve-çalıştırma-local-development)
- [Hata Yanıtları ve İstek Kayıtları](#hata-yanıtları-ve-istek-kayıtları)
- [🧪 Test ve Kalite Güvencesi](#-test-ve-kalite-güvencesi)
- [🧭 Geliştirici Kılavuzu ve Kod Standartları](#-geliştirici-kılavuzu-ve-kod-standartları)
- [🗺️ Yol Haritası (Roadmap)](#️-yol-haritası-roadmap)

---

## 📖 Proje Hakkında ve Vizyon

**Alumni Portal**, üniversite mezunlarının kariyer gelişimlerini desteklemek, mevcut öğrenciler ile mezunlar arasında mentorluk köprüleri kurmak, üniversite etkinlik ve duyurularını tek bir çatı altında toplamak amacıyla geliştirilmektedir.

Projede **Domain-Driven Design (DDD)** ilkeleri, **Temiz MVC mimarisi**, **kalıcı ilişkisel veritabanı (SQLite & PostgreSQL)**, **idempotent seeder altyapısı** ve **otomasyon testleri** esastır.

---

## Marka ve Arayüz Rehberleri

- Marka paleti, tipografi ve Hakkımızda sayfasındaki kart hareketleri. [brand.md](./brand.md)
- Dell 1996 esintili arayüz için renkler, yerleşim ve bileşen kuralları. [DESIGN.md](./DESIGN.md)

## Auth (Kimlik Doğrulama ve Yetkilendirme)

Auth altyapısı Django'nun kullanıcı, grup, izin ve session sistemini kullanır. Giriş bilgileri Django kullanıcı hesabında, topluluk bilgileri `UserProfile` modelinde tutulur; `auth_user` OneToOne ilişkisi bir hesabı en fazla bir profile bağlar. Şifreler Django tarafından özetlenerek saklanır. Tarayıcı ve yönetim API'leri session çereziyle çalışır.

Kimlik doğrulama aktif oturumu, yetkilendirme ise gerçek Django grup üyeliğini ve kayıt sahipliğini kontrol eder. Kayıt formundaki üyelik seçimi veya menüde görünen bağlantılar tek başına işlem yetkisi vermez. Kişisel işlemlerde sahiplik, istek gövdesindeki kullanıcı ID'sinden değil oturumdaki hesaptan belirlenir.

| Auth rotası | Yöntem | Davranış |
| --- | --- | --- |
| `/register/` | GET / POST | Kayıt formu; geçerli gönderimde hesap ve profil oluşturulur, üyelik talebi onaya alınır ve oturum açılır. |
| `/login/` | GET / POST | E-posta veya kullanıcı adı ve şifreyle giriş; güvenli `next` adresine, yoksa `/account/` sayfasına yönlendirme. |
| `/logout/` | POST | CSRF doğrulamasıyla oturumu kapatır ve ana sayfaya yönlendirir; GET `405` döndürür. |
| `/account/` | GET | Oturumdaki hesabın özeti ve üyelik durumu. |
| `/account/profile/` | GET / POST | Kendi profilini tamamlama veya düzenleme; rol ve hesap bağlantısı değiştirilemez. |
| `/account/security/` | GET / POST | Mevcut şifre, yeni şifre ve tekrarıyla şifre değiştirme; başarılı işlemde mevcut oturum korunur. |
| `/admin/` | GET; yönetim formlarında POST | Aktif staff `ADMIN` veya staff superuser için yönetim paneli; ek model izinleri uygulanır. |

### Kayıt ve Hesap Yönetimi

`/register/` sayfası ad soyad, e-posta, doğum tarihi, şehir, üniversite, üyelik türü ve şifre/şifre tekrar alanlarıyla gerçek hesap oluşturur. E-posta ile giriş için `/login/`, hesap ve üyelik durumunu görmek için `/account/` kullanılır. Çıkış işlemi CSRF korumalı POST ile yapılır.

Kayıtta öğrenci/mezun/akademisyen seçimi üyelik talebidir. Hesap ve profil tek transaction'da oluşturulur; kullanıcı oturum açmış olarak hesap ekranına yönlendirilir, grup/izin verilmez. Yönetici `/admin/core/userprofile/` ekranından talepleri onaylar veya reddeder. Bu eylemler `core.approve_membership` izni gerektirir; superuser bu izne sahiptir. Onay, talep edilen topluluk grubunu ekler. Kişisel sayfalar rol ve kayıt sahipliğini sunucuda denetler; genel yönetim CRUD ve API işlemleri yalnızca yöneticilere açıktır.

Yeni üyelik `PENDING` durumundadır; yönetici kararıyla `APPROVED` veya `REJECTED` olur. Giriş yapan her aktif hesap, rolü henüz onaylanmamış olsa da yayındaki duyuruları, sınırlı mezun rehberini ve açık ilanları görebilir; kendi profilini/şifresini yönetebilir ve profilini tamamladıktan sonra kendi adına başvuru yapabilir. İlan ve duyuru yayınlama yetkileri gerçek grup üyeliği gerektirir. Eski, hesaba bağlanmamış profiller isim veya okul eşleşmesiyle otomatik sahiplenilmez.

Kayıtta e-posta boşluklardan temizlenip küçük harfe çevrilir ve mevcut hesaplarda büyük/küçük harf duyarsız mükerrerlik kontrolü yapılır. Gelecekteki doğum tarihi ve eşleşmeyen şifreler reddedilir. Django parola doğrulayıcıları en az 8 karakter, kişisel bilgilere benzememe, yaygın parola ve yalnızca rakam kontrolü uygular. Devre dışı bırakılmış hesaplar giriş yapamaz ve korumalı sayfalara erişemez.

`0006_registration_accounts` migration'ı eski profil ID'lerini ve ilişkili kayıtları korur. Yeni kurulumda `python manage.py migrate` yeterlidir. Alan kuralları ve akış ayrıntıları [ddd.md](./ddd.md#11-kayıt-ve-üyelik-akışı) içinde bulunur.

Kayıt ve üyelik testleri:

```bash
python manage.py test core.test_registration
```

### Yönetim Paneli

`/admin/` adresindeki Türkçe panel; kayıt özetlerini, bekleyen üyelik taleplerini ve kullanıcı/içerik yönetimi bağlantılarını gösterir. Üyelikler ana ekrandan onaylanıp reddedilebilir. Panel bağlantısı yalnızca yönetici hesaplarının portal menüsünde görünür. Giriş ekranları e-posta veya kullanıcı adı kabul eder.

Panele erişim için aktif hesap, `is_staff=True` ve `ADMIN` grubu gerekir; teknik superuser hesapları da erişebilir. `ADMIN` rolü profil, duyuru, ilan, başvuru ve sınırlı hesap yönetimi izinlerini taşır. Hesaplara yönetici rolü verme/kaldırma, kullanıcı listesindeki eylemlerden yapılır. Son aktif yönetici devre dışı bırakılamaz veya rolü kaldırılamaz. Portal yöneticileri teknik superuser hesaplarını ve ham izin tablolarını değiştiremez.

Yeni yönetici oluşturmak için aşağıdaki komut şifreyi iki kez sorar. Mevcut kullanıcı adı varsa hesabı veya şifresini değiştirmez. Şifreler kaynak dosyalara yazılmaz.

```bash
python manage.py create_portal_admin --username admin
```

Panel testleri: `python manage.py test core.test_admin_panel`. Yönetim izinleri ile kişisel sayfaların rol ve sahiplik kuralları uygulanmıştır.

### Kullanıcıya Özel Sayfalar

Hesap alanı mevcut portal tasarımını kullanır; menü gerçek Django gruplarına göre değişir. Aynı hesap birden fazla topluluk rolünü kullanabilir.

| Sayfa | Adres | İşlev / erişim |
| --- | --- | --- |
| Hesabım | `/account/` | Kendi profil ve üyelik bilgileri, rolüne uygun kişisel sayılar ve son başvurular. |
| Profilim | `/account/profile/` | Aktif hesap kendi adını, doğum tarihini, şehrini ve okulunu günceller; rol/e-posta/hesap bağlantısı değiştirilemez. |
| Güvenlik | `/account/security/` | Mevcut şifreyle doğrulama, yeni şifre/tekrar; başarılı değişiklikte oturum korunur. |
| Başvurularım | `/account/applications/` | Profiline bağlı aktif hesap: kendi başvuruları, durum filtresi, beklemedeyken CV/ön yazı düzenleme ve izinli geri çekme. |
| İlanlarım | `/account/jobs/` | `ALUMNI`: ilan oluşturma, kendi ilanını düzenleme/yayından kaldırma, gelen başvuruları değerlendirme. |
| Duyurularım | `/account/announcements/` | `ACADEMIC`: kendi duyurusunu oluşturma, düzenleme ve arşivleme. |
| İlana başvur | `/jobs/<job_id>/apply/` | Profiline bağlı aktif hesap: açık, süresi geçmemiş ilana kendi adına `PENDING` başvuru; mükerrer ve kendi ilanına başvuru engellenir. |

Her kullanıcı yalnızca kendi başvurusunu görür. İlan sahibi yalnızca kendi ilanına gelen CV/ön yazıları okur ve durumu günceller. Kabul edilmiş, reddedilmiş ve geri çekilmiş başvurular kişisel alanda son durumdadır. Yayından kaldırma/arşivleme kayıtları ve başvuruları silmez.

Giriş yapan tüm aktif hesaplar `/users/`, `/jobs/`, `/announcements/` adreslerinde okuma ekranlarını görür. Mezun rehberi ad, okul ve şehir gösterir; doğum tarihi, giriş hesabı ve CV içermez. İlanlar aktif ve süresi dolmamış, duyurular aktif olmalıdır. Eski kişisel iç içe bağlantılar kendi kayıtlarında yeni sayfalara yönlenir; başka hesaba ait kayıt `404`, rol eksikliği `403` döndürür. Eski genel Web yazma işlemleri ve `/api/users/`, `/api/jobs/`, `/api/announcements/`, `/api/applications/` dahil tüm yönetim API alias’ları yönetici gerektirir. Yönetici genel CRUD yetkilerini korur.

`0007_announcement_owner`, nullable `Announcement.author_user` ilişkisini ekler. Eski duyuruların metin yazarından sahiplik tahmin edilmez. Bu migration uygulanırken 88 profil, 24 duyuru, 26 ilan, 2 başvuru ve 2 hesabın önceki alan değerleri ve FK bütünlüğü korunmuştur.

| Temel erişim | Gereksinim | Korunan sınır |
| --- | --- | --- |
| Duyuru, mezun ve açık ilan okuma | Aktif oturum; grup/onay aranmaz. | Taslaklar, süresi dolmuş ilanlar, doğum tarihi ve özel hesap bilgileri gösterilmez. |
| Başvuru oluşturma, takip ve izinli düzenleme/geri çekme | Aktif oturum ve kendi hesabına bağlı profil. | Başvuran ve başlangıç durumu sunucuda atanır; başka adayın CV/başvurusu görülemez. |
| İlan yayınlama / gelen başvuruları değerlendirme | `ALUMNI` ve ilgili ilanın sahibi olmak. | Başka mezunun ilanı veya başvuruları yönetilemez. |
| Duyuru yayınlama | `ACADEMIC` ve ilgili duyurunun sahibi olmak. | Başka akademisyenin duyurusu yönetilemez. |
| Yönetim CRUD/API ve rol atama | Mevcut yönetici erişim kuralları. | Temel okuma ve başvuru hakkı yönetici yetkisi vermez. |

Testler: `python manage.py test core.test_user_space` (41 test).

### Rollere Göre Dinamik Navigasyon

`core/services/navigation_service.py` menüyü aktif oturum, hesaba bağlı profil ve gerçek Django grup üyeliklerinden üretir. Context processor bu tanımı ana sayfaya ve tüm iç sayfalara taşır. Üst menü, alt menü, ana sayfa bölüm kartları ve ana eylem bağlantısı aynı rol bilgisine göre güncellenir.

Her kullanıcı Ana sayfa ve Hakkımızda bağlantılarını görür. Ziyaretçide Kayıt ol/Giriş yap; aktif oturumda Hesabım ve CSRF korumalı POST Çıkış yap gösterilir.

| Rol / durum | Ek gezinme öğeleri |
| --- | --- |
| Ziyaretçi | Üye modülü bağlantısı gösterilmez; korumalı işlemlerde giriş gerekir. |
| Aktif, rolü olmayan / onay bekleyen hesap | Mezunlar, Duyurular, İş ilanları; bağlı profili varsa Başvurularım. |
| `STUDENT` | Mezunlar, Duyurular, İş ilanları, kendi profiline bağlı Başvurularım. |
| `ALUMNI` | Mezunlar, Duyurular, İş ilanları, kendi profiline bağlı İlanlarım ve Başvurularım. |
| `ACADEMIC` | Mezunlar, Duyurular, İş ilanları, Başvurularım, Duyurularım. |
| `ADMIN` | Mezunlar, Duyurular, İş ilanları, tüm Başvurular, Yönetim paneli; alt menüde API belgeleri. |

Temel okuma ve Başvurularım bağlantıları aktif oturum ve profil durumundan gelir. Üyelik talebi yayınlama/yönetim menülerini açmaz; bu bağlantılarda gerçek Django grupları esas alınır. Birden fazla topluluk rolünün bağlantıları birleştirilir ve tekrarlanmaz. Yönetici menüsü global yönetim bağlantılarını kullanır. Kişisel bağlantılar `/account/` altındaki sabit adresleri kullanır; kayıt sahibi oturumdan belirlenir. Profil yoksa kişisel modül bağlantıları gösterilmez; içerikler okunabilir ve ilan detayındaki Profilini tamamla bağlantısından profile geçilebilir. Sadece staff işareti veya tek başına `ADMIN` grubu yönetim menüsünü açmaz; mevcut yönetici erişim kuralı kullanılır.

Aktif bağlantı iç içe rotalarda da `aria-current="page"` ile işaretlenir. Rol değişikliği sonraki istekte menüye yansır. Menü görünürlüğü sunucudaki yetkilendirmeden ayrı bir arayüz kuralıdır; Auth middleware ve Admin izin denetimleri çalışmaya devam eder. Kişisel sayfalarda rol ve kayıt sahipliği; üye listelerinde görünürlük; yönetim API’lerinde yönetici denetimi uygulanır.

Testler: `python manage.py test core.test_navigation`.

### Auth Middleware

`core.middleware.AuthMiddleware`, Django `AuthenticationMiddleware` sonrasında ve `CsrfViewMiddleware` öncesinde çalışır. Varsayılan olarak tüm uygulama view'larında aktif oturum ister; açık sayfalar `@login_not_required` ile belirtilir. Böylece isimsiz rota alias'ları ve gelecekte eklenen view'lar da korunur.

| Erişim | Davranış |
| --- | --- |
| Ana sayfa, hakkında, kayıt/giriş, sağlık kontrolü, demo rotaları ve Swagger belgeleri | Oturumsuz erişilebilir. |
| Kullanıcı, duyuru, iş ilanı, başvuru ve hesap sayfaları | Oturumsuz istek `/login/?next=...` adresine yönlendirilir. |
| Kullanıcı, duyuru, ilan ve başvuru API'leri | Oturumsuz istek HTTP `401` ve `{"status":"error","message":"Bu işlem için giriş yapmalısınız."}` alır. |
| Aktif oturumla yönetim API'lerine erişim | Yönetici rolü yoksa JSON `403` döner; topluluk rolleri bu API'leri açmaz. |
| Kişisel sayfalarda rol veya gerekli profil eksikliği | HTTP `403` döner. |
| Başka kullanıcıya ait veya bulunamayan kişisel kayıt | Sahiplik kapsamında bulunamadığı için HTTP `404` döner. |
| Admin | Django'nun kendi Admin giriş adresi ve staff/izin denetimleri korunur. |
| Bilinmeyen rotalar | Mevcut Web/API `404` davranışı korunur. |

Oturumla yapılan `POST`, `PUT`, `PATCH`, `DELETE` istekleri CSRF doğrulaması gerektirir. Web formları token taşır; kullanıcı sayfasındaki JavaScript ve aynı origin Swagger istekleri `X-CSRFToken` başlığı ekler. CSRF hatalarında API JSON `403` döndürür. GET isteğiyle veri güncelleme/silme engellenmiştir. Korumalı yanıtlar `no-store` ile önbelleğe alınmaz.

Middleware kimlik doğrular ve iş API’lerini yönetici rolüyle sınırlar. Kişisel servisler gerçek grup üyeliğini ve kayıt sahibini doğrular. Onay bekleyen aktif hesap güvenli okuma ekranlarını, kendi profil/şifre ve başvuru işlemlerini kullanabilir. Yayınlama ve yönetim yetkileri bu erişimden bağımsızdır. OpenAPI sözleşmesi session çerezi ile CSRF gereksinimlerini ve `401`/`403` yanıtlarını tanımlar.

```bash
python manage.py test core.test_auth_middleware
```

### Auth Kaynakları ve Testleri

| Sorumluluk | Kaynak |
| --- | --- |
| Kayıt ve giriş formları, parola/alan doğrulaması | [core/forms.py](./core/forms.py) |
| Hesap oluşturma ve üyelik onayı | [registration_service.py](./core/services/registration_service.py), [auth_controller.py](./core/controllers/auth_controller.py) |
| Oturum, yönetim API erişimi ve CSRF hata yanıtları | [core/middleware.py](./core/middleware.py), [core/settings.py](./core/settings.py) |
| Yönetici rolü ve panel erişimi | [admin_service.py](./core/services/admin_service.py), [admin_site.py](./core/admin_site.py) |
| Kişisel işlemlerde rol ve kayıt sahipliği | [user_space_service.py](./core/services/user_space_service.py) |
| Role göre üst menü ve hesap sekmeleri | [navigation_service.py](./core/services/navigation_service.py) |

Auth ile ilgili testleri birlikte çalıştırmak için:

```bash
python manage.py test core.test_registration core.test_auth_middleware core.test_admin_panel core.test_navigation core.test_user_space
```

Bu paket kayıt/üyelik onayı, giriş/çıkış, anonim ve pasif hesap erişimi, CSRF, yönetici izinleri, dinamik menüler, profil/şifre işlemleri ve kullanıcılar arası kayıt erişimini kapsar. Tüm proje testleri için `python manage.py test` kullanılır.

---

## 🏛️ Mimari Tasarım: Django MVT'den Temiz MVC'ye

Geleneksel Django projeleri `views.py` dosyalarında aşırı kod birikmesine (*Fat Views anti-pattern*) yol açabilir. Projemizde kurumsal standartlarda **Temiz MVC (Model-View-Controller)** ve **Servis Katmanı (Service Layer)** uygulanmıştır:

```mermaid
flowchart TD
    subgraph ClientLayer ["1. İstemci Katmanı (Client Layer)"]
        Browser["Tarayıcı (Web Arayüzü)"]
        ApiClient["REST İstemcisi (Mobil / Swagger / Postman)"]
    end

    subgraph ControllerLayer ["2. Controller / Yönlendirme Katmanı"]
        Urls["URL Router (core/urls.py)"]
        WebControllers["Web controller’ları"]
        ApiControllers["API controller’ları"]
    end

    subgraph ServiceLayer ["3. İş Mantığı / Servis Katmanı (Domain Logic)"]
        UserServices["User Services (core/user.py & in-memory)"]
        DomainServices["Duyuru, ilan ve başvuru servisleri (core/services/)"]
    end

    subgraph ModelLayer ["4. Model / Veri Katmanı (Data Access Layer)"]
        ORMModels["Django ORM (UserProfile, Announcement, JobPosting, Application)"]
        Database[("Veritabanı: SQLite3 / PostgreSQL 16")]
        Factories["Factories & Seeders (core/database/)"]
    end

    subgraph PresentationLayer ["5. View / Sunum Katmanı (Presentation)"]
        Templates["HTML Şablonları (templates/*.html)"]
        Serializers["JSON DTOs & Serializers"]
    end

    Browser -->|HTTP GET/POST| Urls
    ApiClient -->|HTTP REST İstekleri| Urls

    Urls --> WebControllers
    Urls --> ApiControllers

    WebControllers -->|İş İstekleri| DomainServices
    WebControllers -->|İş İstekleri| UserServices
    ApiControllers -->|İş İstekleri| DomainServices
    ApiControllers -->|İş İstekleri| UserServices

    DomainServices -->|ORM / SQL| ORMModels
    UserServices -->|ORM / SQL| ORMModels
    Factories -.->|Veri Tohumlama| ORMModels
    ORMModels <--> Database

    WebControllers -->|Context Data| Templates
    ApiControllers -->|DTO Data| Serializers

    Templates --> Middleware["Yanıt middleware’i (404, 5xx ve istek logger’ı)"]
    Serializers --> Middleware
    Middleware -->|HTML yanıt| Browser
    Middleware -->|JSON yanıt| ApiClient
```

### Sorumlulukların Ayrımı (Separation of Concerns - SoC)

| Klasik MVC | Django Karşılığı | Projedeki Konumu | Sorumluluk ve İlkeler |
| :--- | :--- | :--- | :--- |
| **Model (M)** | Model | `core/models.py` | Kullanıcı, duyuru, iş ilanı ve başvuru modelleri ile ORM kısıtları ve indeksler. |
| **View (V)** | Template & DTO | `templates/` & JSON DTO | **Sunum Katmanı:** HTML şablonları veya REST JSON DTO yanıtlarının hazırlanması. |
| **Controller (C)** | View & Controller | `core/controllers/` | **İstek Karşılama & Orkestrasyon:** HTTP fiillerini karşılar, yetkilendirmeyi ve servis çağrılarını yönetir. |
| **Service Layer** | Business Logic | `core/services/` | **İş Mantığı (Domain):** Validasyonlar, filtreleme algoritmaları, ACID transaction yönetimi (*Skinny Controller, Rich Service*). |
| **Middleware** | Middleware | `core/middleware.py` | Web ve API hata yanıtları ile tamamlanan isteklerin kaydı. |

---

## 📂 Proje Dizin Yapısı

Standardize edilmiş proje mimarisi aşağıdaki şekilde organize edilmiştir:

```text
alumni/
├── manage.py                   # Django yönetim aracı (CLI)
├── requirements.txt            # Python bağımlılıkları (Django, psycopg2-binary vb.)
├── swagger.json                # OpenAPI 3.0 REST API spesifikasyon sözleşmesi
├── ddd.md                      # [DDD] Domain-Driven Database Design reçetesi & sözleşmesi
├── db.sqlite3                  # Yerel SQLite3 ACID veritabanı
├── db.sqlite3.backup           # Canlı veri koruma yedeği
├── logs/
│   └── error.logs              # Uygulama başlatıldığında oluşturulan yerel 5xx kayıt dosyası
├── Dockerfile                  # Container imaj tanımı (Python 3.13-slim)
├── docker-compose.yml          # Standart Docker Compose orkestrasyonu (Web + PostgreSQL)
├── docker_compose.yml          # Docker Compose alternatif alias dosyası
├── .dockerignore               # Container build context filtre kuralları
├── .env                        # [GİZLİ] Yerel ortam değişkenleri ve secret anahtarlar (chmod 600)
├── env.example                 # Ortam değişkenleri örnek şablonu
├── .example.env                # Alternatif ortam değişkenleri şablonu
├── .env.example                # Docker uyumlu ortam değişkenleri şablonu
├── .gitignore                  # Git sızıntı önleme ve dosya dışlama kuralları
├── README.md                   # Proje ana dokümantasyonu ve mimari rehber
│
├── core/                       # Çekirdek uygulama ve proje konfigürasyonu
│   ├── __init__.py
│   ├── apps.py                 # Core uygulama yapılandırması
│   ├── settings.py             # Veritabanı, middleware, logger ve güvenlik ayarları
│   ├── middleware.py           # İstek logger'ı, ortak 404 ve 5xx guardian
│   ├── urls.py                 # Merkezi rota tanımları ve URL mapping
│   ├── admin.py                # Django Admin model kayıtları
│   ├── models.py               # UserProfile, Announcement, JobPosting ve Application
│   ├── views.py                # View yönlendirmeleri ve controller köprüleri
│   │
│   ├── controllers/            # [C] CONTROLLER KATMANI (Temiz MVC)
│   │   ├── user_controller.py             # UserController: Web HTML Kullanıcı CRUD
│   │   ├── api_user_controller.py         # ApiUserController: REST API Kullanıcı CRUD
│   │   ├── announcement_controller.py     # AnnouncementController: Web HTML Duyuru CRUD (DB Connected)
│   │   ├── api_announcement_controller.py # ApiAnnouncementController: REST API Duyuru CRUD (DB Connected)
│   │   ├── job_posting_controller.py     # Web ilan yönetimi
│   │   ├── api_job_posting_controller.py # REST API ilan yönetimi
│   │   ├── application_controller.py    # Web başvuru yönetimi
│   │   ├── api_application_controller.py # REST API başvuru yönetimi
│   │   ├── user_urls.py                   # Web User rotaları
│   │   ├── api_urls.py                    # REST API User rotaları
│   │   ├── announcement_urls.py           # Web Announcement rotaları
│   │   └── api_announcement_urls.py       # REST API Announcement rotaları
│   │
│   ├── services/               # [Service Layer] VERİTABANI SERVİS KATMANI
│   │   ├── __init__.py
│   │   ├── announcement_service.py # Duyuru işlemleri
│   │   ├── job_posting_service.py  # İlan kuralları ve işlemleri
│   │   └── application_service.py  # Başvuru kuralları ve işlemleri
│   │
│   ├── database/               # [Factory & Seeder] VERİTABANI TOHUMLAMA MİMARİSİ
│   │   ├── __init__.py
│   │   ├── base.py             # BaseFactory ve BaseSeeder soyut sınıfları
│   │   ├── data_pools.py       # Zengin Türkçe isim, şehir, okul ve duyuru havuzları
│   │   ├── factories/          # Model Factories (UserProfileFactory, AnnouncementFactory)
│   │   └── seeders/            # Idempotent Seeders (User, Announcement, DatabaseSeeder)
│   │
│   ├── management/             # DJANGO CUSTOM CLI KOMUTLARI
│   │   └── commands/
│   │       └── seed.py         # `python manage.py seed` komutu
│   │
│   ├── migrations/             # Veritabanı şema göç dosyaları
│   │   ├── 0001_initial.py     # UserProfile tablosu göçü
│   │   ├── 0002_announcement.py # Announcement tablosu göçü
│   │   ├── 0003_jobposting.py   # JobPosting tablosu göçü
│   │   ├── 0004_application.py  # Application tablosu göçü
│   │   └── 0005_job_posting_field_rules.py # Başlık sınırı ve isteğe bağlı alanlar
│   │
│   └── tests.py                # Model, rota, seeder ve middleware testleri
│
├── templates/                  # [V] VIEW KATMANI: HTML Görünümleri
│   ├── index.html              # Ana karşılama sayfası ve interaktif rota paneli
│   ├── about.html              # Proje hakkında bilgilendirme sayfası
│   ├── users.html              # Kullanıcı kayıt formu ve veri tablosu
│   ├── announcements.html      # Veritabanı destekli Duyuru Yönetim Paneli
│   ├── job_postings.html       # İlan listesi, detay ve yayınlama formu
│   ├── applications.html       # Başvuru yönetimi
│   ├── 404.html                # Ortak web 404 sayfası
│   ├── server_error.html       # Ortak web 5xx sayfası
│   └── swagger.html            # Canlı Swagger UI REST API dokümantasyon konsolu
│
├── model.py                    # Saf Python User domain modeli
├── user.py                     # In-memory User CRUD servisi
├── announcement_model.py       # Saf Python Announcement domain modeli
├── announcement.py             # In-memory Announcement CRUD servisi
├── test_controllers.py         # User Controller testleri (7 test)
├── test_announcements.py       # Announcement Controller in-memory testleri (9 test)
└── test_in_memory_user.py      # In-memory User CRUD testleri (12 test)
```

---

## 🛠️ Teknoloji Yığını

| Katman | Teknoloji | Açıklama |
| :--- | :--- | :--- |
| **Backend Dili** | [Python 3.12+](https://www.python.org/) | Tip güvenliği ve modern Python özellikleri |
| **Web Çatısı** | [Django 6.1+](https://www.djangoproject.com/) | Kurumsal seviye MVC web mimarisi |
| **İlişkisel Veritabanı** | [SQLite3](https://www.sqlite.org/) / [PostgreSQL 16](https://www.postgresql.org/) | Akıllı hibrit mimari: Yerelde SQLite3, Docker'da PostgreSQL |
| **Konteynerizasyon** | [Docker](https://www.docker.com/) & [Docker Compose](https://docs.docker.com/compose/) | İzole geliştirme ortamı ve mikro servis mimarisi |
| **Tohumlama & Test Verisi**| Custom Factory & Seeder | Modüler, tip güvenli ve %100 idempotent veri üretimi |
| **API Standartı** | [OpenAPI 3.0.0](https://swagger.io/specification/) | Endüstri standardı REST API şeması |
| **API Arayüzü** | [Swagger UI](https://swagger.io/tools/swagger-ui/) | Etkileşimli API test ve dokümantasyon konsolu |
| **Frontend** | HTML5, CSS3, JavaScript | Modern, duyarlı ve kullanıcı dostu arayüzler |
| **Test Çerçevesi** | Django Test Framework (unittest) | 217 birim ve entegrasyon testi |

---

## ✨ Temel Özellikler

- **🗄️ Veritabanı Destekli Modüller**
  - Kullanıcı profilleri, duyurular, iş ilanları ve başvurular SQLite veya PostgreSQL’de saklanır.
- **🌱 Idempotent Veritabanı Seeder Mimarisi:**
  - Tekrarlı çalıştırmalarda mükerrer kayıt üretmeyen akıllı tohumlama sistemi (`python manage.py seed`).
- **🐳 Sıfır Konfigürasyonlu Docker Altyapısı:**
  - PostgreSQL 16 veritabanı, sağlık kontrolü (`healthcheck`), kalıcı volume ve canlı reload ile tek komutta hazır.
- **🔐 Kurumsal Güvenlik ve Gizlilik Standartları:**
  - Kriptografik anahtarlar, `.env` dosya izinleri (`chmod 600`), `.gitignore` ve `.dockerignore` sızıntı korumaları.
- **🧩 Çift Dilli Parametre Desteği:**
  - Hem formlarda hem API'da Türkçe (`isim`, `dogum_tarihi`, `sehir`, `okul`, `baslik`, `icerik`) ve İngilizce (`name`, `birth_date`, `city`, `school`, `title`, `content`) tam uyumluluk.
- **🛡️ Hata Yönetimi ve İstek Kayıtları**
  - Web hataları ortak 404 ve 5xx sayfalarını kullanır. API hata yanıtları JSON döner.
  - İstekler terminalde iki satırlı tabloda görünür. 5xx kayıtları `logs/error.logs` dosyasına da eklenir.

### İş İlanı Alan Kuralları

| Alan | Kural |
| :--- | :--- |
| `title` | Zorunlu, 3–120 karakter. Üst sınır veritabanında da uygulanır. |
| `company_name` | Zorunlu, en az 2 karakter. API isteklerinde `company` adı da kabul edilir. |
| `location` | İsteğe bağlı. API isteklerinde `city` adı da kabul edilir. |
| `description` | İsteğe bağlı. Girildiğinde en az 10 karakter. |
| `contact_email` | Yeni ilan ve tam güncelleme için geçerli bir e-posta adresi zorunlu. |

Web formundan yayımlanan yeni ilanlar varsayılan olarak aktiftir. Aktif ve son başvuru tarihi geçmemiş ilanlar başvuru kabul eder. `PUT` işleminde gönderilmeyen şehir ve açıklama boşaltılır. `PATCH` işleminde gönderilmeyen alanlar korunur.

---

## 🚦 Gerçekleştirilen Rotalar ve API Kataloğu

### 🌐 Web Kullanıcı Arayüzü Rotaları

| Metot | Rota | Controller / View | CRUD Operasyonu | Çıktı / Şablon |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | `home` | Landing Page | `templates/index.html` |
| `GET` | `/about/` | `about` | Bilgilendirme | `templates/about.html` |
| `GET` | `/users/` | `user_list_view` | **USER READ ALL:** Kullanıcı listesi & form | `templates/users.html` |
| `POST`| `/users/create/` | `user_create_view` | **USER CREATE:** Yeni kullanıcı kaydı | `templates/users.html` (`201`) |
| `GET` | `/users/<int:user_id>/` | `user_detail_view` | **USER READ SINGLE:** Tekil kullanıcı detayı | `templates/users.html` |
| `POST`| `/users/<int:user_id>/update/` | `user_update_view` | **USER UPDATE:** Kullanıcı güncelleme | `templates/users.html` |
| `POST`| `/users/<int:user_id>/delete/` | `user_delete_view` | **USER DELETE:** Kullanıcı silme | `templates/users.html` |
| `GET` | `/announcements/` | `AnnouncementController` | **ANNOUNCEMENT READ:** Duyuru listesi & arama | `templates/announcements.html` |
| `POST`| `/announcements/create/` | `AnnouncementController` | **ANNOUNCEMENT CREATE:** Veritabanına yeni duyuru | `templates/announcements.html` (`201`) |
| `GET` | `/announcements/<int:id>/` | `AnnouncementController` | **ANNOUNCEMENT DETAIL:** Tekil duyuru detayı | `templates/announcements.html` |
| `POST`| `/announcements/<int:id>/update/` | `AnnouncementController` | **ANNOUNCEMENT UPDATE:** Duyuru güncelleme | `templates/announcements.html` |
| `POST`| `/announcements/<int:id>/delete/` | `AnnouncementController` | **ANNOUNCEMENT DELETE:** Duyuru silme | `templates/announcements.html` |
| `GET`, `POST` | `/jobs/`, `/users/<user_id>/jobs/` | `JobPostingController` | İlan listeleme ve yayımlama | `templates/job_postings.html` |
| `GET`, `POST` | `/applications/`, `/jobs/<job_id>/applications/`, `/users/<user_id>/applications/` | `ApplicationController` | Başvuru listeleme ve oluşturma | `templates/applications.html` |

### 🚀 REST API Uç Noktaları

| Metot | Rota | Açıklama | Başarılı Yanıt |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/healt/` *(veya `/api/health/`)* | Sistem sağlık kontrolü (Health Check) | `200 OK` |
| `GET` | `/api/users/` | Tüm kullanıcıları JSON listele | `200 OK` |
| `POST`| `/api/users/` | Yeni kullanıcı kaydet (JSON body) | `201 Created` |
| `GET` | `/api/users/<int:id>/` | Tekil kullanıcı detayı | `200 OK` *(Yoksa `404`)* |
| `PUT` | `/api/users/<int:id>/` | Kullanıcıyı tam güncelle | `200 OK` *(Eksikse `400`)* |
| `PATCH`| `/api/users/<int:id>/` | Kullanıcıyı kısmi güncelle | `200 OK` |
| `DELETE`| `/api/users/<int:id>/` | Belirtilen kullanıcıyı sil | `200 OK` |
| `GET` | `/api/announcements/` | Tüm duyuruları veritabanından listele | `200 OK` |
| `POST`| `/api/announcements/` | Veritabanına yeni duyuru ekle (JSON body) | `201 Created` |
| `GET` | `/api/announcements/<int:id>/` | Tekil duyuru JSON detayı | `200 OK` *(Yoksa `404`)* |
| `PUT` | `/api/announcements/<int:id>/` | Duyuruyu tam güncelle (PUT) | `200 OK` |
| `PATCH`| `/api/announcements/<int:id>/` | Duyuruyu kısmi güncelle (PATCH) | `200 OK` |
| `DELETE`| `/api/announcements/<int:id>/` | Belirtilen duyuruyu sil (DELETE) | `200 OK` |
| `GET`, `POST` | `/api/jobs/`, `/api/users/<user_id>/jobs/` | İlanları listele veya ilan oluştur | `200 OK`, `201 Created` |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/jobs/<job_id>/`, `/api/users/<user_id>/jobs/<job_id>/` | İlanı görüntüle, güncelle veya sil | `200 OK` |
| `GET`, `POST` | `/api/applications/`, `/api/jobs/<job_id>/applications/`, `/api/users/<user_id>/applications/` | Başvuruları listele veya başvuru oluştur | `200 OK`, `201 Created` |

---

## 🌱 Database Factory ve Idempotent Seeder Mimarisi

Geliştirme ve test süreçlerinde tutarlı, gerçekçi ve tekrar çalıştırılabilir test verileri üretmek amacıyla `core/database/` altında kapsamlı bir **Factory & Seeder** mimarisi kurulmuştur:

```bash
# 1. Standart tohumlama (10 kullanıcı, 5 duyuru - İdempotent)
python manage.py seed

# 2. Özel adetlerle tohumlama
python manage.py seed --users 25 --announcements 10

# 3. Sıfırlayarak baştan temiz tohumlama (Mevcut verileri temizler ve seed eder)
python manage.py seed --fresh --no-input

# 4. Deterministik tohumlama (Tekrarlanabilir random seed)
python manage.py seed --seed 42

# 5. Sadece çekirdek verileri tohumla (0 dinamik kayıt)
python manage.py seed --users 0 --announcements 0
```

> **%100 Idempotent Güvencesi:** Çekirdek kayıtlar `filter().first()` ile sorgulanır. Komut üst üste 10 kez çalıştırılsa dahi mükerrer kayıt oluşturmaz!

---

## 🐳 Docker ve Konteynerizasyon Altyapısı

Django web imajı `python:3.13-slim` tabanını kullanır. Docker Compose, PostgreSQL 16 hazır olduğunda web konteynerinde migration’ları çalıştırır ve uygulamayı başlatır.

```bash
# Konteynerleri derleyip arka planda başlatın
docker compose up -d --build

# Canlı web loglarını izleyin
docker compose logs -f web

# Konteynerleri durdurun
docker compose down
```

- **Sağlık Kontrolü (`healthcheck`):** PostgreSQL `pg_isready` ile hazır olmadan Django ayağa kalkmaz.
- **Kalıcı Veri:** `postgres_data` volume'ü ile konteyner silinse dahi veritabanı korunur.
- **Canlı Senkronizasyon:** Kod değişiklikleri doğrudan konteyner içine yansır.

---

## 🔐 Ortam Değişkenleri ve Güvenlik Önlemleri

- Yerel ortam değişkenlerini `.env` dosyasında tutun ve dosya izinlerini `chmod 600` ile sınırlandırın.
- Git ve Docker derleme bağlamı yerel `.env` dosyasını ve `logs/` dizinini dışarıda bırakır. [`.gitignore`](./.gitignore) ve [`.dockerignore`](./.dockerignore)
- Yerel kurulum şablonu SQLite’ı seçer. [`env.example`](./env.example)

```bash
# .env dosyasını yalnızca ilk kurulumda oluşturun
test -f .env || cp env.example .env
chmod 600 .env
```

---

## 📐 Domain-Driven Database Design (`ddd.md`) Sözleşmesi

Projenin veritabanı mimarisi, ERD şeması, bounded context haritası ve veri sözlüğü kök dizindeki [**`ddd.md`**](./ddd.md) dosyasında kayıt altına alınmıştır.

> [!IMPORTANT]
> ### ⚠️ Kritik Mimari Kural: `ddd.md` Senkronizasyon Sözleşmesi
> 
> 1. Veritabanı modellerinde (`core/models.py`), migration'larda veya tablolarda yeni bir alan eklendiğinde, silindiğinde ya da değiştirildiğinde,
> 2. `README.md` dosyasında veritabanını, şemaları veya veri mimarisini ilgilendiren herhangi bir güncelleme yapıldığında,
> 3. Domain iş kuralları veya Bounded Context sınırları genişletildiğinde,
> 
> **Kök dizindeki [`ddd.md`](./ddd.md) dosyasının da EŞZAMANLI olarak güncellenmesi zorunludur.**  
> `ddd.md` bu projenin yaşayan veritabanı tasarım reçetesidir; kod ve dokümantasyon arasındaki bütünlük asla bozulamaz.

---

## 📄 Swagger / OpenAPI 3.0 Dokümantasyonu

OpenAPI 3.0 tanımı sağlık kontrolü ve kullanıcı uç noktaları ile iş ilanlarının doğrudan ve kullanıcıya bağlı `POST`, `PUT` ve `PATCH` işlemlerini kapsar. İlan istek şemaları başlık sınırını, zorunlu alanları ve isteğe bağlı şehir ile açıklama alanlarını gösterir.

- 🌐 **Swagger UI Konsolu:** [http://127.0.0.1:8000/api/swagger/](http://127.0.0.1:8000/api/swagger/)
- 📄 **OpenAPI JSON Şeması:** [http://127.0.0.1:8000/api/swagger.json](http://127.0.0.1:8000/api/swagger.json) *(veya kök dizindeki [`swagger.json`](./swagger.json))*

> ### ⚠️ Mimari Kural: `swagger.json` Güncelleme Sözleşmesi
> REST API rotalarında, parametrelerinde veya gövde şemalarında yapılan her değişiklikte [`swagger.json`](./swagger.json) dosyasının da güncellenmesi zorunludur.

---

## 💻 Yerel Kurulum ve Çalıştırma (Local Development)

### 1. Önkoşullar
- **Python 3.12 veya üzeri**
- `pip` ve `venv`

Komutları `manage.py` dosyasının bulunduğu `alumni` dizininde çalıştırın. Yerelde mevcut `.env` dosyasıyla SQLite kullanmak için `DB_ENGINE=django.db.backends.sqlite3` değerini ayarlayın. Docker Compose, web konteynerine PostgreSQL ayarlarını ve `db` servis adresini verir.

### 2. Adım Adım Kurulum

```bash
# 1. Proje dizinine girin
cd /path/to/alumni

# 2. Sanal ortamı oluşturun ve aktif edin
python3 -m venv .venv
source .venv/bin/activate

# 3. Bağımlılıkları yükleyin
pip install -r requirements.txt

# 4. Ortam dosyasını ilk kurulumda hazırlayın
test -f .env || cp env.example .env
chmod 600 .env

# 5. Veritabanı tablolarını uygulayın (SQLite)
python manage.py migrate

# 6. İsteğe bağlı olarak demo verisi ekleyin
python manage.py seed --users 10 --announcements 5

# 7. Geliştirme sunucusunu başlatın
python manage.py runserver
```

Tarayıcıdan erişim adresleri:
- **Ana Sayfa:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Kullanıcı Yönetimi:** [http://127.0.0.1:8000/users/](http://127.0.0.1:8000/users/)
- **Duyuru Yönetimi (DB):** [http://127.0.0.1:8000/announcements/](http://127.0.0.1:8000/announcements/)
- **İş İlanları:** [http://127.0.0.1:8000/jobs/](http://127.0.0.1:8000/jobs/)
- **Başvurular:** [http://127.0.0.1:8000/applications/](http://127.0.0.1:8000/applications/)
- **Swagger API Dokümantasyonu:** [http://127.0.0.1:8000/api/swagger/](http://127.0.0.1:8000/api/swagger/)
- **Admin Paneli:** [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## Hata Yanıtları ve İstek Kayıtları

| Durum | Web yanıtı | REST API yanıtı |
| :--- | :--- | :--- |
| `404` | Tanımsız adresler ve bulunamayan kayıtlar, istenen URL’de ortak [404 sayfasını](./templates/404.html) gösterir. | Tanımsız API rotaları JSON hata mesajı döndürür. Tanımlı rotalarda kayıt bulunamadığında controller’ın hata mesajı kullanılır. |
| `500–599` | Guardian, asıl HTTP durum koduyla ortak [sunucu hata sayfasını](./templates/server_error.html) gösterir. | Guardian, asıl HTTP durum koduyla genel bir JSON hata mesajı döndürür. |

5xx yanıtlarında istemciye genel bir açıklama verilir ve yanıtın önbelleğe alınması engellenir. Varsa `Retry-After` başlığı korunur. İstek logger’ı son HTTP durumunu, metodu, istek yolunu ve işlem süresini terminalde iki satırda gösterir.

```text
time      method  route            res.type  duration
07.41.45  get     /olmayan-sayfa/  404       3ms
```

`500–599` aralığındaki istekler aynı biçimde `logs/error.logs` dosyasına eklenir. Dosya uygulama başlatıldığında oluşturulur. Sunucu çalışırken aşağıdaki komutlarla web ve API için `404` yanıtlarını, sağlık kontrolü için `200` yanıtını ve sunucu terminalindeki kayıtları görebilirsiniz.

```bash
curl -i http://127.0.0.1:8000/api/health/
curl -i http://127.0.0.1:8000/olmayan-sayfa/
curl -i http://127.0.0.1:8000/api/olmayan-rota/
tail -f logs/error.logs
```

---

## 🧪 Test ve Kalite Güvencesi

Proje dizininde `python manage.py test` komutuyla **217 testin** tamamını çalıştırabilirsiniz. Hata senaryoları otomatik testlerde kontrollü olarak oluşturulur.

```bash
# İş ilanı modeli ve rotaları
python manage.py test core.tests.JobPostingModelTestCase core.tests.JobPostingRoutesTestCase

# Logger, ortak 404 sayfası ve 5xx guardian
python manage.py test core.tests.RequestLoggingTestCase core.tests.NotFoundMiddlewareTestCase core.tests.ServerErrorGuardianTestCase

# Migration durumu ve model uyumu
python manage.py migrate --check
python manage.py makemigrations --check --dry-run
```

### Test Kapsamı
- **Model testleri** kullanıcı, duyuru, iş ilanı ve başvuru modellerini kapsar. İlan testleri 120 karakter sınırını ve isteğe bağlı alanları doğrular.
- **Factory & Seeder Testleri:** Nesne üretimi (`build`, `create`, `create_batch`), idempotent tekrar tohumlama, CLI `seed` komutu testi.
- **Database CRUD Entegrasyon Testleri:** Web HTML ve REST API üzerinden veritabanına yazma, okuma, güncelleme ve silme doğrulaması.
- **Swagger ve rota testleri** OpenAPI şemasına erişimi, rota yanıtlarını ve son eğik çizgi desteğini doğrular.
- **Kişisel sayfa testleri** profil/şifre, başvuru yaşam döngüsü, ilan/duyuru sahipliği, özel CV erişimi, rol ve CSRF kontrollerini doğrular.
- **Middleware testleri** hizalı terminal kaydını, ortak web 404 sayfasını, API JSON hata yanıtlarını ve `500` ile `503` durumlarını doğrular.

---

## 🧭 Geliştirici Kılavuzu ve Kod Standartları

1. **Katman Sınırlarına Uyun:** View/Controller içinde doğrudan karmaşık SQL/iş mantığı yazmayın; `core/services/` katmanını kullanın.
2. **`ddd.md` ve `swagger.json` Senkronizasyonu:** Model veya API değiştiğinde bu iki dokümanı eşzamanlı güncelleyin.
3. **Idempotency Kuralı:** Yeni bir seeder yazdığınızda mükerrer kayıt üretmediğinden (`filter().first()` veya `get_or_create`) emin olun.
4. **Test Yazma Zorunluluğu:** Eklenen her yeni servis, model veya endpoint için karşılık gelen test senaryolarını ekleyin.

---

## 🗺️ Yol Haritası (Roadmap)

- [x] **Aşama 1: Temel Çekirdek ve Altyapı**
  - [x] Django, SQLite ve PostgreSQL Docker entegrasyonu
  - [x] Temiz MVC mimari standardizasyonu
  - [x] Kullanıcı CRUD sistemi (Web Arayüzü & REST API)
  - [x] Duyuru (Announcement) CRUD sistemi ve veritabanı bağlantısı (DB Connection)
  - [x] Domain-Driven Database Design reçetesi ([`ddd.md`](./ddd.md))
  - [x] Database Factory ve Idempotent Seeder mimarisi (`python manage.py seed`)
  - [x] Güvenlik sertleştirmesi (`.env`, `chmod 600`, `.gitignore`, `.dockerignore`)
  - [x] İstek logger’ı, ortak 404 sayfası, 5xx guardian ve hata kayıt dosyası
  - [x] Otomatik test paketi (**217 test**)
- [ ] **Aşama 2: Kimlik Doğrulama ve Rol Yönetimi**
  - [x] Session tabanlı kayıt, e-posta ile giriş/çıkış ve hesap ekranı
  - [x] Hesap–profil bağlantısı ve yönetici onaylı üyelik talepleri
  - [x] Türkçe yönetim paneli, `ADMIN` grubu ve yönetici hesabı oluşturma komutu
  - [x] Varsayılan oturum koruması, Web giriş yönlendirmesi, API `401` ve session/CSRF entegrasyonu
  - [x] Öğrenci, Mezun ve Akademisyen rolleri için kişisel sayfalar, kayıt sahipliği ve yönetim API erişimi
- [ ] **Aşama 3: Mezun Rehberi & Gelişmiş Arama**
  - [ ] Mezuniyet yılı, bölüm, sektör ve şirkete göre filtreleme
  - [ ] LinkedIn ve profesyonel portfolyo entegrasyonları
- [x] **Aşama 4: Kariyer & İş İlanları Panosu**
  - [x] Mezunlar tarafından staj/iş ilanı paylaşımı
  - [x] Başvuru takip sistemi
- [ ] **Aşama 5: Mentorluk & Etkinlik Modülü**
  - [ ] Öğrenci - Mezun mentorluk eşleştirme sistemi
  - [ ] Üniversite etkinlikleri ve buluşma takvimi
