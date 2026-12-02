# 📐 Domain-Driven Database Design (DDD) & Veritabanı Yol Haritası Reçetesi

- **Proje** Alumni Portal (Alumni Management System)
- **Son güncelleme** 2 Aralık 2026
- **Doküman sürümü** v1.14.0 (Cloudinary profil fotoğrafları)
- **Durum** Kayıt, oturum, yönetim paneli, kişisel sayfalar ve rol/sahiplik kontrolleri mevcut

---

## 📌 İçindekiler

1. [Giriş ve Reçetenin Amacı](#1-giriş-ve-reçetenin-amacı)
2. [Mevcut Durum Analizi (As-Is State)](#2-mevcut-durum-analizi-as-is-state)
   - [2.1. SQLite Veritabanı ve `core_userprofile` Verileri](#21-sqlite-veritabanı-ve-core_userprofile-verileri)
   - [2.2. In-Memory Modeller (`User` ve `Announcement`)](#22-in-memory-modeller-user-ve-announcement)
   - [2.3. Çift Dilli (TR / EN) Parametre Eşleme Mimarisi](#23-çift-dilli-tr--en-parametre-eşleme-mimarisi)
   - [2.4. Mevcut Kullanıcı ve Yetkilendirme Durumu](#24-mevcut-kullanıcı-ve-yetkilendirme-durumu)
3. [Domain-Driven Design (DDD) Mimarisi ve Bounded Context'ler](#3-domain-driven-design-ddd-mimarisi-ve-bounded-contextler)
   - [3.1. Bounded Context Haritası](#31-bounded-context-haritası)
   - [3.2. Varlıklar (Entities) ve Değer Nesneleri (Value Objects)](#32-varlıklar-entities-ve-değer-nesneleri-value-objects)
   - [3.3. Bounded Context Sorumlulukları](#33-bounded-context-sorumlulukları)
   - [3.4. Kullanıcı Türleri ve Roller](#34-kullanıcı-türleri-ve-roller)
   - [3.5. Rol ve Yetki Matrisi](#35-rol-ve-yetki-matrisi)
   - [3.6. Kayıt Sahipliği ve Yetkilendirme Kuralları](#36-kayıt-sahipliği-ve-yetkilendirme-kuralları)
4. [Hedef Veritabanı Şeması (To-Be Database Schema)](#4-hedef-veritabanı-şeması-to-be-database-schema)
   - [4.1. Varlık İlişki Diyagramı (ERD)](#41-varlık-i̇lişki-diyagramı-erd)
   - [4.2. Tablo Detayları ve Veri Sözlüğü](#42-tablo-detayları-ve-veri-sözlüğü)
     - [A. `core_userprofile` (Mevcut - Genişletilebilir)](#a-core_userprofile-mevcut---genişletilebilir)
     - [B. `core_announcement` (Duyuru Tablosu)](#b-core_announcement-duyuru-tablosu)
     - [C. `core_alumnidetail` (Mezuniyet & Kariyer Uzantısı - Faz 2)](#c-core_alumnidetail-mezuniyet--kariyer-uzantısı---faz-2)
     - [D. `core_jobposting` (İş & Staj İlanları Tablosu - Faz 3 / Kariyer Portalı)](#d-core_jobposting-i̇ş--staj-i̇lanları-tablosu---faz-3--kariyer-portalı)
     - [E. `core_application` (İş & Staj Başvuruları Tablosu - Faz 3 / Kariyer Portalı)](#e-core_application-i̇ş--staj-başvuruları-tablosu---faz-3--kariyer-portalı)
   - [4.3. Kimlik ve Rol Şeması (Planlanan)](#43-kimlik-ve-rol-şeması)
5. [Veri Bütünlüğü, İndeksleme ve Kısıtlar (Constraints)](#5-veri-bütünlüğü-i̇ndeksleme-ve-kısıtlar-constraints)
   - [5.1. İndeksleme Stratejisi](#51-i̇ndeksleme-stratejisi)
   - [5.2. Veri Doğrulama (Validation Rules)](#52-veri-doğrulama-validation-rules)
   - [5.3. Başvuru Durum Geçişleri ve Yetkili Aktörler (Planlanan)](#53-başvuru-durum-geçişleri-ve-yetkili-aktörler)
6. [Veri Göçü (Data Migration) ve Veri Koruma Stratejisi](#6-veri-göçü-data-migration-ve-veri-koruma-stratejisi)
7. [Adım Adım Veritabanı İnşa Reçetesi (Execution Roadmap)](#7-adım-adım-veritabanı-i̇nşa-reçetesi-execution-roadmap)
   - [Adım 1: Reçete ve Sözleşme Kabulü (ddd.md)](#adım-1-reçete-ve-sözleşme-kabulü-dddmd)
   - [Adım 2: Django ORM Modellerinin İnşası](#adım-2-django-orm-modellerinin-i̇nşası)
   - [Adım 3: Django Migration'larının Oluşturulması ve Uygulanması](#adım-3-django-migrationlarının-oluşturulması-ve-uygulanması)
   - [Adım 4: Servis Katmanının Hibrit / Veritabanı Uyumlu Hale Getirilmesi](#adım-4-servis-katmanının-hibrit--veritabanı-uyumlu-hale-getirilmesi)
   - [Adım 5: Controller, Web View ve REST API Köprülenmesi](#adım-5-controller-web-view-ve-rest-api-köprülenmesi)
   - [Adım 6: Swagger / OpenAPI 3.0 Dokümantasyon Güncellemesi](#adım-6-swagger--openapi-30-dokümantasyon-güncellemesi)
   - [Adım 7: Kapsamlı Test Doğrulaması](#adım-7-kapsamlı-test-doğrulaması)
   - [Adım 8: Kariyer & İş İlanları Tablosunun İnşası (JobPosting)](#adım-8-kariyer--i̇ş-i̇lanları-tablosunun-i̇nşası-jobposting)
   - [Adım 9: Başvuru Yönetimi Tablosu & Doğrudan/İç İçe Rotaların İnşası (Application)](#adım-9-başvuru-yönetimi-tablosu--doğrudani̇ç-i̇çe-rotaların-i̇nşası-application)
   - [Adım 10: Kimlik Doğrulama ve Rol Bazlı Yetkilendirme](#adım-10-kimlik-doğrulama-ve-rol-bazlı-yetkilendirme)
8. [Database Factory & Seeder Mimarisi](#8-database-factory--seeder-mimarisi)
9. [Doğrulama ve Kalite Kriterleri (Acceptance Checklist)](#9-doğrulama-ve-kalite-kriterleri-acceptance-checklist)
10. [HTTP Hata Yanıtları ve İstek Kayıtları](#10-http-hata-yanıtları-ve-i̇stek-kayıtları)
11. [Kayıt ve Üyelik Akışı](#11-kayıt-ve-üyelik-akışı)
12. [Auth Middleware ve Erişim Sözleşmesi](#12-auth-middleware-ve-erişim-sözleşmesi)
13. [Yönetim Paneli ve ADMIN Rolü](#13-yönetim-paneli-ve-admin-rolü)
14. [Dinamik Navigasyon](#14-dinamik-navigasyon)
15. [Kullanıcıya Özel Sayfalar](#15-kullanıcıya-özel-sayfalar)
16. [Katmanlar ve Dış Servis Sınırı](#16-katmanlar-ve-dış-servis-sınırı)
17. [Parola Sıfırlama ve E-posta Akışı](#17-parola-sıfırlama-ve-e-posta-akışı)
18. [Cloudinary ve Profil Fotoğrafı](#18-cloudinary-ve-profil-fotoğrafı)

---

## 1. Giriş ve Reçetenin Amacı

Bu doküman (`ddd.md`), **Alumni Portal (Mezun Yönetim Portalı)** projesinin **Veritabanı Katmanının (Database Layer)** Domain-Driven Design (DDD) ve Temiz MVC ilkelerine göre tasarlanması, kurulması ve verilerin kalıcı hale getirilmesi sürecinde geliştirici ekibe rehberlik eden **ana teknik reçetedir**.

### Temel Hedefler:
1. **Sıfır Veri Kaybı (Data Preservation):** Mevcut `db.sqlite3` içinde bulunan kullanıcı kayıtlarının zarar görmeden korunması.
2. **In-Memory'den Kalıcı Veritabanına Geçiş:** Daha önce saf Python (`announcement.py`) ile bellekte çalışan duyuru sisteminin Django ORM üzerinden ilişkisel veritabanına taşınması.
3. **Mimarinin Korunması:** Projede kurulan `Model -> Service -> Controller -> View/Serializer` katmanlı yapısının bozulmaması.
4. **Çift Yönlü Uyumluluk:** Testlerde kullanılan `In-Memory` yapılar ile üretimdeki `Database` yapıları arasında pürüzsüz geçiş sağlanması.
5. **Genişletilebilirlik:** Mevcut kariyer/iş ilanı ve başvuru modüllerinin; Kimlik Doğrulama (Auth), Mezun Rehberi ve Mentorluk modülleriyle bütünleştirilmesi.
6. **Rol ve Kayıt Sahipliği:** Öğrenci, mezun, akademisyen ve yöneticinin işlemlerini tanımlamak; ziyaretçi erişimini sınırlamak ve her işlemi rolün yanında ilgili kaydın sahipliğine göre doğrulamak.

---

## 2. Mevcut Durum Analizi (As-Is State)

Mevcut şema önceki SQLite incelemesine dayanır. 2 Aralık 2026 güncellemesinde `core/models.py`, controller ve servis katmanları, `core/settings.py`, `core/admin.py` ve `README.md` yol haritası esas alınmıştır. Aşağıda **mevcut** olarak belirtilen davranışlarla **planlanan** rol kuralları ayrı tutulur.

### 2.1. SQLite Veritabanı ve `core_userprofile` Verileri

Yerel veritabanı (`db.sqlite3`) `core_userprofile`, `core_announcement`, `core_jobposting` ve `core_application` tablolarını içerir. Kullanıcı profilinin ilk şeması aşağıdadır; `0006_registration_accounts` ile eklenen hesap ve üyelik alanları Bölüm 4.3'te, `0008_profile_avatar` fotoğraf alanları Bölüm 18'de açıklanır.

```sql
CREATE TABLE "core_userprofile" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" varchar(150) NOT NULL,
    "birth_date" date NOT NULL,
    "city" varchar(100) NOT NULL,
    "school" varchar(200) NOT NULL,
    "created_at" datetime NOT NULL
);
```

Eski profil kayıtlarına rol veya hesap bağlantısı otomatik atanmaz. Yeni kayıtlardaki `requested_role` yalnızca üyelik talebidir; yetki, onay sonrası Django grubundan gelir. İsim, doğum tarihi, okul ve mevcut kayıt ID'si rol atamak için kanıt değildir.

> [!IMPORTANT]
> Veritabanı dönüşümü ve yeni migration süreçlerinde `core_userprofile` tablosu asla silinmemeli (`DROP TABLE`), var olan kayıtlar korunmalıdır.

### 2.2. In-Memory Modeller (`User` ve `Announcement`)

Projede veritabanından bağımsız çalışan iki saf Python (dataclass) modeli bulunmaktadır:

1. **`User` (`model.py` & `user.py`):**
   - Bellekte `_USERS_DB: Dict[int, User]` ve `_STORAGE_LOCK` ile tutulur.
   - Alanlar: `id`, `name`, `birth_date`, `city`, `school`, `created_at`.
   - Validasyon: `name` >= 2 karakter, tüm alanlar zorunlu, tarih ayrıştırma (`YYYY-MM-DD`, `DD.MM.YYYY`, `DD/MM/YYYY`, `DD-MM-YYYY`).

2. **`Announcement` (`announcement_model.py` & `announcement.py`):**
   - Bellekte `_ANNOUNCEMENTS_DB: Dict[int, Announcement]` ve `_STORAGE_LOCK` ile tutulur.
   - Alanlar: `id`, `title`, `content`, `author`, `category`, `is_active`, `created_at`.
   - Validasyon: `title` >= 3 karakter, `content` >= 5 karakter, `author` zorunlu.
   - Web ve API controller’ları varsayılan olarak `core/services/announcement_service.py` üzerinden ORM tablosunu kullanır. Bellek içi mod `use_in_memory=True` ile kullanılabilir.

### 2.3. Çift Dilli (TR / EN) Parametre Eşleme Mimarisi

Sistemde hem Türkçe hem İngilizce JSON alanları ve form parametreleri desteklenmektedir:

| Standart Alan (İngilizce) | Türkçe Karşılığı (Alias) | Model / DB Alanı | Veri Tipi | İlgili Tablo / Context |
| :--- | :--- | :--- | :--- | :--- |
| `name` | `isim` | `name` | String (150) | `core_userprofile` |
| `birth_date` | `dogum_tarihi` | `birth_date` | Date | `core_userprofile` |
| `city` | `sehir`, `şehir` | `city` | String (100) | `core_userprofile` |
| `school` | `okul` | `school` | String (200) | `core_userprofile` |
| `title` | `baslik` | `title` | String (200) | `core_announcement` |
| `content` | `icerik` | `content` | Text | `core_announcement` |
| `author` | `yazar` | `author` | String (100) | `core_announcement` |
| `category` | `kategori` | `category` | String (50) | `core_announcement` |
| `is_active` | `aktif_mi`, `yayinda_mi` | `is_active` | Boolean | `core_announcement`, `core_jobposting` |
| `title` | `is_basligi`, `baslik` | `title` | String (120) | `core_jobposting` |
| `company_name` / `company` | `sirket`, `sirket_adi` | `company_name` | String (150) | `core_jobposting` |
| `description` | `aciklama`, `is_tanimi`, `icerik` | `description` | Text | `core_jobposting` |
| `employment_type` | `is_tipi`, `calisma_sekli`, `istihdam_turu` | `employment_type` | String (50) | `core_jobposting` |
| `location` / `city` | `konum`, `sehir` | `location` | String (100) | `core_jobposting` |
| `salary_range` | `maas_araligi`, `maas` | `salary_range` | String (100) | `core_jobposting` |
| `contact_email` | `iletisim_eposta`, `email`, `eposta` | `contact_email` | Email / String (100) | `core_jobposting` |
| `application_url` | `basvuru_linki`, `basvuru_adresi`, `url` | `application_url` | URL / String (255) | `core_jobposting` |
| `deadline` | `son_basvuru_tarihi`, `bitis_tarihi` | `deadline` | Date | `core_jobposting` |
| `poster_id` | `ilan_sahibi_id`, `kullanici_id` | `poster_id` | Integer (FK) | `core_jobposting` |
| `job_id` | `ilan_id`, `is_ilani_id` | `job_id` | Integer (FK) | `core_application` |
| `applicant_id` | `basvuran_id`, `mezun_id` | `applicant_id` | Integer (FK) | `core_application` |
| `cover_letter` | `on_yazi`, `motivasyon_mektubu` | `cover_letter` | Text | `core_application` |
| `resume_url` | `cv_linki`, `ozgecmis_linki` | `resume_url` | URL / String (255) | `core_application` |
| `status` | `durum`, `basvuru_durumu` | `status` | String (30) | `core_application` |

### 2.4. Mevcut Kullanıcı ve Yetkilendirme Durumu

| Bileşen | Kaynak kodundaki mevcut durum | Rol tasarımına etkisi |
| :--- | :--- | :--- |
| `UserProfile` | Nullable `auth_user` ilişkisi, `requested_role` ve `membership_status` alanları mevcut. | Yeni kayıt hesabıyla eşleşir; eski profil CRUD işlemi tek başına giriş hesabı veya rol oluşturmaz. |
| Django Auth / Admin | Kayıt, e-posta ile giriş, POST ile çıkış ve oturum gerektiren hesap ekranı mevcut. | Yetkili yönetici üyelik taleplerini Admin'den onaylar/reddeder; onay seçilen grubu ekler. |
| Portal Web / REST API | Üye okuma ekranları, kişisel `/account/` sayfaları ve yönetici CRUD/API alanı ayrılmıştır. | Kişisel işlemlerde grup ve sahiplik; genel CRUD/API işlemlerinde yönetici denetimi uygulanır. |
| İlan / başvuru ilişkileri | Sahiplik oturumdaki `auth_user`–profil ilişkisinden atanır. | Aday kendi başvurusu, mezun kendi ilanı ve gelen başvurularıyla sınırlıdır. |
| Duyuru yazarı | `author` görünen etiket; nullable `author_user` gerçek sahip FK’sidir. | Akademisyen yalnızca kendisine bağlı duyuruları yönetir. |
| Proje yol haritası | Kişisel işlemlerde RBAC ve sahiplik mevcut. | Yönetim akışlarını aynı durum geçişleriyle sınırlama ve rol bazlı demo seeder ayrı geliştirmelerdir. |

---

## 3. Domain-Driven Design (DDD) Mimarisi ve Bounded Context'ler

Alumni Portal'ın domain sınırları 4 ana **Bounded Context**'e ayrılmıştır.

```mermaid
flowchart TB
    subgraph Context1 ["1. Kullanıcı & Profil Context'i (User & Profile Context)"]
        UserProfile["UserProfile (Entity - Mevcut DB)"]
        UserDomain["User (Pure Domain Model)"]
        AuthUser["Giriş hesabı (mevcut profil ilişkisi)"]
        Role["Django Group (onaylanan üyelik)"]
    end

    subgraph Context2 ["2. Duyuru & İletişim Context'i (Announcement Context)"]
        Announcement["Announcement (Entity - ORM)"]
        Category["AnnouncementCategory (Value Object: Genel, Kariyer, Etkinlik)"]
    end

    subgraph Context3 ["3. Mezun & Kariyer Context'i (Alumni & Career Context - Faz 2/3)"]
        AlumniDetail["AlumniDetail (Entity)"]
        JobPosting["JobPosting (Entity)"]
        Application["Application (Entity)"]
        Company["CompanyInfo (Value Object)"]
    end

    subgraph Context4 ["4. Etkinlik & Mentorluk Context'i (Event & Mentorship Context - Faz 4/5)"]
        Event["Event (Entity)"]
        Mentorship["MentorshipApplication (Entity)"]
    end

    AuthUser -.->|Üyelik N:M| Role
    AuthUser -.->|Profil 1:1| UserProfile
    UserProfile -.->|Genişletir 1:1| AlumniDetail
    UserProfile -.->|Yayınlar 1:N| Announcement
    UserProfile -.->|İlan Verir 1:N| JobPosting
    UserProfile -.->|Başvurur 1:N| Application
    JobPosting -.->|Başvuru Alır 1:N| Application
    UserProfile -.->|Düzenler / Katılır N:M| Event
    UserProfile -.->|Mentor / Mentee 1:N| Mentorship
```

### 3.1. Bounded Context Haritası

1. **User & Identity Context:**
   - Öğrenci, mezun ve akademisyenlerin profil bilgilerini; giriş hesabı, yönetici yetkisi ve rol üyeliklerinden ayrı yönetir. Akademisyen ve yönetici farklı rollerdir.
2. **Communication & Announcement Context:**
   - Kurumun, mezunlar ofisinin veya yöneticilerin yaptığı duyuru, bülten ve bilgilendirmelerin yayını, kategorilendirilmesi ve arşivini yönetir.
3. **Alumni Directory & Career Context (Mezun Rehberi & Kariyer Context'i):**
   - Mezunların profesyonel iş hayatı, sektör, şirket, pozisyon ve staj/iş fırsatlarının (`JobPosting`) ve bu ilanlara yapılan başvuruların (`Application`) yönetildiği context. Hedef yetki modelinde mezunlar ve yöneticiler ilan paylaşabilir; öğrenciler ve mezunlar kendi adlarına başvurabilir (`ApplicationStatus` yaşam döngüsü).
4. **Events & Mentorship Context (Gelecek):**
   - Mezun buluşmaları, seminerler ve öğrenci-mezun mentorluk eşleşmeleri.

### 3.2. Varlıklar (Entities) ve Değer Nesneleri (Value Objects)

- **Entities (Kimliği Olan Varlıklar):**
  - `UserProfile` (ID tabanlı benzersiz kullanıcı kimliği)
  - Django `User` ve `Group` (Giriş hesabı ve onaylanan rol üyelikleri. Saf Python `User` modeliyle karıştırılmamalıdır.)
  - `Announcement` (ID tabanlı benzersiz duyuru kimliği)
  - `JobPosting` (ID tabanlı iş ve staj ilanı varlığı; kariyer fırsatları ve başvuru takibi)
  - `Application` (ID tabanlı iş/staj başvurusu varlığı; ilan ile başvuran öğrenci/mezun arasındaki ilişkiyi ve başvuru sürecini yönetir)
  - `AlumniDetail` (Planlanan 1:1 kariyer ve mezuniyet uzantısı; varlığı tek başına yetki vermez.)
- **Value Objects (Durumu ve Değeriyle Tanımlananlar):**
  - `ApplicationStatus` (`PENDING`: Beklemede, `IN_REVIEW`: İncelemede, `ACCEPTED`: Kabul Edildi, `REJECTED`: Reddedildi, `WITHDRAWN`: Geri Çekildi)
  - `EmploymentType` (`FULL_TIME`: Tam Zamanlı, `PART_TIME`: Yarı Zamanlı, `INTERNSHIP`: Stajyer, `REMOTE`: Uzaktan, `HYBRID`: Hibrit, `CONTRACT`: Sözleşmeli)
  - `JobPostingStatus` (`DRAFT`: Taslak, `ACTIVE`: Yayında, `CLOSED`: Kapanmış, `EXPIRED`: Süresi Dolmuş)
  - `SalaryRange` (Opsiyonel maaş skalası ve para birimi)
  - `ApplicationChannel` (Doğrudan e-posta veya harici web başvuru URL'i)
  - `DateRange` (Başlangıç ve Bitiş tarihleri)
  - `AnnouncementCategory` (`GENEL`, `KARIYER`, `ETKINLIK`, `DUYURU`)
  - `EducationLevel` (`LISANS`, `YUKSEK_LISANS`, `DOKTORA`, `MEZUN`)

### 3.3. Bounded Context Sorumlulukları

| Context | Sorumluluk | Yetkilendirme sınırı |
| :--- | :--- | :--- |
| Kimlik ve profil | Giriş, hesap–profil eşleştirmesi, rol atama ve profil yönetimi | Kullanıcı kendi profilini; yönetici hesap ve rol üyeliklerini yönetir. |
| Duyuru | Kurumsal duyuruların hazırlanması ve yayını | Akademisyen kendi duyurularını; yönetici tüm duyuruları yönetir. |
| Kariyer ve başvuru | İlan paylaşma, aday başvurusu ve değerlendirme | Mezun kendi ilanını; aday kendi başvurusunu; ilan sahibi kendi ilanına gelen başvuruları yönetir. Yönetici genel yönetim yapar. |
| Etkinlik ve mentorluk | Gelecekteki etkinlikler ve mentor–öğrenci eşleşmeleri | Rol beklentileri aşağıda belirtilir; modül uygulanırken ayrı işlem ve sahiplik kuralları tanımlanır. |

### 3.4. Kullanıcı Türleri ve Roller

Bu bölümdeki kişisel sayfa ve üye okuma kuralları **uygulanmış davranıştır**. Yönetici CRUD alanı geniş yönetim yetkilerini korur. Projede tanımlanan üniversite topluluğu ve mevcut modüller esas alınmıştır; ayrı bir işveren/şirket hesabı şu an kapsamda değildir. `company_name`, ilan bilgisidir ve kullanıcı rolü oluşturmaz.

Kayıt formundaki öğrenci/mezun/akademisyen seçimi uygulanmıştır; seçim yetki vermez. Yeni profil `PENDING` durumundadır. `core.approve_membership` iznine sahip yönetici onayladığında ilgili grup üyeliği eklenir. `user_space_service` kişisel işlemlerde rol, sahiplik ve başvuru durumunu doğrular. Yönetim CRUD/API rotaları yalnızca yöneticilere açıktır.

| Kullanıcı türü | Rol kodu / Django grubu | Temel sorumluluk | Gelecek modüllerdeki rolü |
| :--- | :--- | :--- | :--- |
| Ziyaretçi | Grup yok; oturum açılmamış | Ana sayfa, hakkında, kayıt/giriş ve public yardımcı sayfaları görüntüler. | Üyelik gerektiren işlemler için giriş yapar. |
| Öğrenci | `STUDENT` | Kendi profilini düzenler; iş/staj ilanlarına başvurur ve kendi başvurularını takip eder. | Mentorluk talep eder ve etkinliklere katılır. |
| Mezun | `ALUMNI` | Kendi profilini ve ilanlarını yönetir; kendi ilanına gelen başvuruları değerlendirir; başka ilanlara başvurabilir. | Mentor olabilir ve mezun ağına katılır. |
| Akademisyen | `ACADEMIC` | Kendi profilini ve oluşturduğu kurumsal duyuruları yönetir. | Akademik etkinlik ve mentorluk süreçlerine katkı sağlar. |
| Yönetici | `ADMIN` | Kullanıcı/rol yönetimi ile tüm duyuru, ilan ve başvuruların yönetimini yürütür. | Etkinlik ve mentorluk süreçlerini yönetir. |

Rol üyelikleri Django `Group` üzerinden tutulur; ayrıca `UserProfile.role` veya ikinci bir rol tablosu eklenmez. Bir hesap birden fazla gruba üye olabilir; örneğin mezun bir akademisyen `ALUMNI` ve `ACADEMIC` yetkilerini birlikte kullanabilir. Kişisel başvuru tüm aktif hesaplara açıktır; hesaba bağlı profil gerekir. Yayınlama ve yönetim yetkileri gerçek grup üyeliklerinden gelir.

`is_staff`, Django Admin'e giriş koşullarından biridir; tek başına portal yöneticisi yetkisi vermez. Admin ekranları ayrıca Django model izinlerini denetler. `is_superuser` teknik yönetim içindir; günlük portal yönetimi `ADMIN` grubuyla yürütülür. Rol atama ve kaldırma yalnızca yetkili yönetim akışından yapılır; kullanıcı profil formuyla kendisine rol veremez.

### 3.5. Rol ve Yetki Matrisi

**Uygulanan matris:** “Kendi”, oturumdaki hesaba bağlı profili veya bu profilin oluşturduğu kaydı; “Tümü”, yönetim kapsamındaki kayıtları ifade eder. Birden fazla topluluk rolünün izinleri birleştirilir; kişisel sayfalarda sahiplik ve başvuru kuralları uygulanır. Yönetici CRUD işlemleri geniş yetkilerini korur.

Duyuru, sınırlı mezun rehberi ve açık ilan okuma aktif oturum gerektirir; grup veya üyelik onayı aranmaz. Rolü olmayan/onay bekleyen aktif hesap da kendi profilini ve güvenliğini yönetebilir, bağlı profili varsa kendi adına başvuru yapabilir. Güncel kişisel rotalar Bölüm 15’tedir.

| İşlem | Ziyaretçi | Öğrenci | Mezun | Akademisyen | Yönetici |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Yayındaki duyuru ve açık ilanları okuma | Hayır | Evet | Evet | Evet | Evet |
| Üye rehberini görüntüleme | Hayır | Sınırlı profil | Sınırlı profil | Sınırlı profil | Tümü |
| Profil bilgisi düzenleme | Hayır | Kendi | Kendi | Kendi | Tümü |
| Hesap etkinleştirme/devre dışı bırakma ve rol atama | Hayır | Hayır | Hayır | Hayır | Evet |
| Duyuru oluşturma | Hayır | Hayır | Hayır | Evet | Evet |
| Duyuru düzenleme ve yayına alma/kaldırma | Hayır | Hayır | Hayır | Kendi | Tümü |
| İş/staj ilanı oluşturma | Hayır | Hayır | Evet | Hayır | Evet |
| İlan düzenleme ve yayından kaldırma | Hayır | Hayır | Kendi | Hayır | Tümü |
| İş/staj başvurusu oluşturma | Hayır | Kendi adına | Kendi adına | Kendi adına | Bağlı profiliyle kendi adına |
| Başvuru ve CV görüntüleme | Hayır | Kendi başvurusu | Kendi başvurusu / kendi ilanına gelenler | Kendi başvurusu | Tümü |
| Ön yazı/CV düzenleme ve başvuruyu geri çekme | Hayır | Kendi, izinli durumda | Kendi, izinli durumda | Kendi, izinli durumda | Bağlı profiliyle kendi başvurusu |
| Başvuruyu inceleme, kabul veya reddetme | Hayır | Hayır | Kendi ilanına gelenler | Hayır | Tümü |

Rolü olmayan veya onay bekleyen aktif hesaplar da matrisin okuma ve kendi adına başvuru işlemlerini kullanır. İlan/duyuru yayınlama, başvuru değerlendirme ve yönetim işlemlerinde grup ve sahiplik denetimi sürer.

Üye rehberindeki sınırlı profil; ad, okul, şehir ve paylaşımı uygun kariyer alanlarını kapsar. Doğum tarihi ve başvuru/CV bilgileri rehber yanıtına dahil edilmez. Üye rehberi `portal/directory.html` ile yalnızca ad, okul ve şehir sunar; tam yönetim `to_dict()` çıktısını kullanmaz.

### 3.6. Kayıt Sahipliği ve Yetkilendirme Kuralları

1. **İşlemi yapan hesap:** Korumalı portal işlemleri doğrulanmış ve aktif giriş hesabını kullanır. Hesaba bağlanmamış eski profiller üzerinden kişisel işlem yapılamaz. Atanmamış veya bilinmeyen gruplar ek yetki sağlamaz.
2. **Sunucunun belirlediği sahiplik:** Olağan kullanıcı akışında `poster_id`, `applicant_id` ve `author_user_id` oturumdaki hesaba bağlı profilden belirlenir. Kişisel formlar gövdedeki sahiplik/rol alanlarını ve TR/EN alias’larını işlemez; sahiplik oturumdan gelir. Yönetim CRUD/API alanı ayrı geniş yönetim yetkileri kullanır.
3. **İç içe rotalar:** `/users/<user_id>/...` adresindeki ID giriş yapan hesabın ID'si değildir; `UserProfile.id` değeridir. Önce hesap–profil bağı ve rol, sonra üst–alt kayıt ilişkisi kontrol edilir. Aynı politika doğrudan, iç içe ve `/create/`, `/update/`, `/patch/`, `/delete/` rota alias'larında uygulanır.
4. **İlan sahipliği:** Mezun yalnızca `job.poster_id == actor_profile.id` olan ilanı değiştirebilir ve bu ilana gelen başvuruları değerlendirebilir. Kendi açtığı ilana başvuramaz. Sahibi olmayan eski ilanları yalnızca yönetici yönetir.
5. **Duyuru sahipliği:** Akademisyen yalnızca `announcement.author_user_id == actor_profile.id` olan duyuruyu yönetebilir. Serbest metin `author` eşitliğinden sahiplik çıkarılmaz; eski sahipsiz duyuruları yönetici yönetir.
6. **Başvuru sınırları:** Aday kendi ön yazısını/CV'sini ve izinli geri çekme işlemini yönetir; kendisini kabul edemez. İlan sahibi adayın başvuru metnini/CV'sini değiştiremez. `job_id` ve `applicant_id` oluşturma sonrasında değiştirilemez. Durum geçişleri Bölüm 5.3'e uyar.
7. **Veri koruma:** Normal portal akışında hesabı devre dışı bırakma ve ilanı yayından kaldırma tercih edilir. Kişisel alan fiziksel silme sunmaz. Yönetici CRUD alanındaki `CASCADE` silme davranışını ayrıca sınırlama işi planlanmaktadır. Geri çekme başvuruyu silmez; `WITHDRAWN` yapar.
8. **Katmanlar:** Controller doğrulanmış aktörü servise iletir; servis rolü, kayıt sahipliğini ve durum geçişini denetler. Liste sorguları ve detay erişimleri aynı kapsama göre filtrelenir. Şablondaki buton görünürlüğü yetki denetiminin yerine geçmez; Kişisel Web servisleri domain kurallarını uygular; yönetim Web/API ve Admin yalnızca yetkili yöneticilere açılır, genel CRUD davranışını korur.

---

## 4. Hedef Veritabanı Şeması (To-Be Database Schema)

### 4.1. Varlık İlişki Diyagramı (ERD)

İlk diyagram **mevcut dört domain modelini** gösterir. Hesap/rol ilişkileri Bölüm 4.3'te; henüz uygulanmamış mezuniyet uzantısı Bölüm 4.2.C'dedir.

```mermaid
erDiagram
    CORE_USERPROFILE {
        int id PK "Auto Increment"
        string name "NOT NULL, max 150"
        date birth_date "NOT NULL"
        string city "NOT NULL, max 100"
        string school "NOT NULL, max 200"
        datetime created_at "Auto now add"
        int auth_user_id FK, UK "Nullable, Django hesabı"
        string requested_role "Boş veya STUDENT, ALUMNI, ACADEMIC"
        string membership_status "NONE, PENDING, APPROVED, REJECTED"
        string avatar_url "Boş veya HTTPS görsel URL, max 500"
        string avatar_public_id "Boş veya Cloudinary kaynak ID, max 255"
    }

    CORE_ANNOUNCEMENT {
        int id PK "Auto Increment"
        int author_user_id FK "Nullable, UserProfile ilişkisi"
        string title "NOT NULL, max 200"
        text content "NOT NULL"
        string author "NOT NULL, default Mezunlar Koordinatörlüğü"
        string category "NOT NULL, default Genel, max 50"
        boolean is_active "NOT NULL, default True"
        datetime created_at "Auto now add"
    }

    CORE_JOBPOSTING {
        int id PK "Auto Increment"
        int poster_id FK "Nullable, UserProfile ilişkisi"
        string title "NOT NULL, max 120 (Pozisyon Adı)"
        string company_name "NOT NULL, max 150 (Şirket/Kurum)"
        text description "NOT NULL, boş olabilir (İş Tanımı)"
        string employment_type "NOT NULL, default FULL_TIME, max 50"
        string location "NOT NULL, max 100, boş olabilir (Şehir veya Remote)"
        string salary_range "Nullable, max 100 (Opsiyonel Maaş)"
        string contact_email "NOT NULL, max 100 (Başvuru E-posta)"
        string application_url "Nullable, max 255 (Web Başvuru Linki)"
        boolean is_active "NOT NULL, default True"
        date deadline "Nullable (Son Başvuru Tarihi)"
        datetime created_at "Auto now add"
        datetime updated_at "Auto now"
    }

    CORE_APPLICATION {
        int id PK "Auto Increment"
        int job_id FK "NOT NULL, JobPosting ilişkisi"
        int applicant_id FK "NOT NULL, UserProfile ilişkisi"
        text cover_letter "NOT NULL, boş olabilir (Ön Yazı / Motivasyon)"
        string resume_url "Nullable, max 255 (CV / Özgeçmiş Linki)"
        string status "NOT NULL, default PENDING, max 30"
        datetime created_at "Auto now add"
        datetime updated_at "Auto now"
    }

    CORE_USERPROFILE o|--o{ CORE_JOBPOSTING : "ilan verir / paylaşır (1:N)"
    CORE_USERPROFILE o|--o{ CORE_ANNOUNCEMENT : "duyuru oluşturur (1:N)"
    CORE_USERPROFILE ||--o{ CORE_APPLICATION : "başvuruda bulunur (1:N)"
    CORE_JOBPOSTING ||--o{ CORE_APPLICATION : "başvuru toplar (1:N)"
```

### 4.2. Tablo Detayları ve Veri Sözlüğü

#### A. `core_userprofile` (Mevcut - Genişletilebilir)
Bu tablo mevcut SQLite veritabanında çalışmaktadır.

| Alan Adı (DB) | Python ORM Tipi | SQL Tipi | Kısıtlar (Constraints) | Açıklama |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `BigAutoField` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Tekil kullanıcı ID'si |
| `name` | `CharField(max_length=150)` | `VARCHAR(150)` | `NOT NULL` | Adı Soyadı |
| `birth_date` | `DateField` | `DATE` | `NOT NULL` | Doğum Tarihi |
| `city` | `CharField(max_length=100)` | `VARCHAR(100)` | `NOT NULL` | Yaşadığı Şehir |
| `school` | `CharField(max_length=200)` | `VARCHAR(200)` | `NOT NULL` | Okulu / Üniversitesi |
| `created_at` | `DateTimeField(auto_now_add=True)`| `DATETIME` | `NOT NULL` | Oluşturulma Zamanı |
| `auth_user_id` | `OneToOneField(settings.AUTH_USER_MODEL)` | `INTEGER` | `NULL, UNIQUE, ON DELETE SET_NULL` | Giriş hesabı; eski profillerde boş |
| `requested_role` | `CharField(max_length=10, choices=MembershipRole.choices)` | `VARCHAR(10)` | `NOT NULL, BLANK` | Üyelik talebi; varsayılan boş, yetki vermez |
| `membership_status` | `CharField(max_length=10, choices=MembershipStatus.choices)` | `VARCHAR(10)` | `NOT NULL` | Eski kayıtta `NONE`, yeni kayıtta `PENDING` |
| `avatar_url` | `URLField(max_length=500, blank=True, default='')` | `VARCHAR(500)` | `NOT NULL, BLANK` | Profil fotoğrafının sunucuda üretilen HTTPS gösterim URL'si |
| `avatar_public_id` | `CharField(max_length=255, blank=True, default='')` | `VARCHAR(255)` | `NOT NULL, BLANK` | Cloudinary kaynağının kullanıcıya bağlı ID'si |

#### B. `core_announcement` (Duyuru Tablosu)

`announcement_model.py` saf modelinden türetilen Django ORM tablosu.

| Alan Adı (DB) | Python ORM Tipi | SQL Tipi | Kısıtlar (Constraints) | Varsayılan Değer | Açıklama |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `BigAutoField` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | - | Tekil duyuru ID'si |
| `title` | `CharField(max_length=200)` | `VARCHAR(200)` | `NOT NULL` | - | Duyuru Başlığı (min 3 kar.) |
| `content` | `TextField` | `TEXT` | `NOT NULL` | - | Duyuru İçeriği (min 5 kar.) |
| `author` | `CharField(max_length=100)` | `VARCHAR(100)` | `NOT NULL` | `'Mezunlar Koordinatörlüğü'` | Yayınlayan Birim/Kişi |
| `author_user_id` | `ForeignKey(UserProfile)` | `INTEGER` | `NULL, ON DELETE SET_NULL` | Gerçek duyuru sahibi; 0007 ile eklendi |
| `category` | `CharField(max_length=50)` | `VARCHAR(50)` | `NOT NULL, db_index=True` | `'Genel'` | Kategori |
| `is_active` | `BooleanField` | `BOOLEAN` | `NOT NULL, db_index=True` | `True` | Yayında Olma Durumu |
| `created_at` | `DateTimeField(auto_now_add=True)`| `DATETIME` | `NOT NULL` | `now()` | Yayınlanma Zamanı |

#### C. `core_alumnidetail` (Mezuniyet & Kariyer Uzantısı - Faz 2)
İlerleyen aşamada kullanıcıyı zenginleştirecek 1:1 profil tablosu.

| Alan Adı | Tip | Kısıtlar | Açıklama |
| :--- | :--- | :--- | :--- |
| `user_id` | `OneToOneField(UserProfile)` | `NOT NULL, ON DELETE CASCADE` | İlgili kullanıcı |
| `graduation_year` | `PositiveIntegerField` | `NULL, BLANK` | Mezuniyet Yılı |
| `department` | `CharField(150)` | `NULL, BLANK` | Bölüm / Program |
| `current_company` | `CharField(150)` | `NULL, BLANK` | Çalıştığı Şirket |
| `current_title` | `CharField(150)` | `NULL, BLANK` | Pozisyon / Unvan |
| `linkedin_url` | `URLField` | `NULL, BLANK` | LinkedIn Profili |

#### D. `core_jobposting` (İş & Staj İlanları Tablosu - Faz 3 / Kariyer Portalı)

İş, staj ve proje bazlı çalışma fırsatlarını ilişkisel veritabanında saklayan çekirdek modeldir. `core_userprofile` ile opsiyonel Foreign Key ilişkisi ilanı yayınlayan profili gösterir. Hedef yetki modelinde ilanı mezun veya yönetici yayınlar; partner kurum adı ayrı bir giriş hesabı veya işveren rolü anlamına gelmez.

##### Veri Sözlüğü (Data Dictionary)

| Alan Adı (DB) | Python ORM Tipi | SQL Tipi | Kısıtlar (Constraints) | Varsayılan Değer | Açıklama |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `BigAutoField` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | - | Tekil ilan ID'si |
| `poster_id` | `ForeignKey(UserProfile)` | `INTEGER` | `NULL, BLANK, ON DELETE SET_NULL, db_index=True` | `NULL` | İlanı açan mezun/kullanıcı (Opsiyonel FK) |
| `title` | `CharField(max_length=120)` | `VARCHAR(120)` | `NOT NULL, db_index=True, CHECK (LENGTH(title) <= 120)` | - | Zorunlu pozisyon başlığı (3–120 karakter) |
| `company_name` | `CharField(max_length=150)` | `VARCHAR(150)` | `NOT NULL, db_index=True` | - | Zorunlu şirket / kurum adı (min 2 karakter) |
| `description` | `TextField(blank=True)` | `TEXT` | `NOT NULL, BLANK` | `""` | İsteğe bağlı iş tanımı |
| `employment_type` | `CharField(max_length=50)` | `VARCHAR(50)` | `NOT NULL, db_index=True` | `'FULL_TIME'` | Çalışma şekli (Full-Time, Staj, Remote vs.) |
| `location` | `CharField(max_length=100, blank=True)` | `VARCHAR(100)` | `NOT NULL, BLANK, db_index=True` | `""` | İsteğe bağlı şehir veya çalışma konumu |
| `salary_range` | `CharField(max_length=100)` | `VARCHAR(100)` | `NULL, BLANK` | `NULL` | Ücret skalası (Opsiyonel) |
| `contact_email` | `EmailField(max_length=100)` | `VARCHAR(100)` | `NOT NULL` | - | Oluşturma ve tam güncellemede zorunlu başvuru e-postası |
| `application_url` | `URLField(max_length=255)` | `VARCHAR(255)` | `NULL, BLANK` | `NULL` | Harici başvuru formu bağlantısı |
| `is_active` | `BooleanField` | `BOOLEAN` | `NOT NULL, db_index=True` | `True` | Yayında olma durumu |
| `deadline` | `DateField` | `DATE` | `NULL, BLANK, db_index=True` | `NULL` | Son başvuru tarihi |
| `created_at` | `DateTimeField(auto_now_add=True)`| `DATETIME` | `NOT NULL` | `now()` | İlan oluşturulma zamanı |
| `updated_at` | `DateTimeField(auto_now=True)` | `DATETIME` | `NOT NULL` | `now()` | Son güncelleme zamanı |

##### Hedef SQL DDL Şeması (`SQLite` & `PostgreSQL` Uyumlu)

```sql
CREATE TABLE "core_jobposting" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "poster_id" integer NULL REFERENCES "core_userprofile" ("id") DEFERRABLE INITIALLY DEFERRED,
    "title" varchar(120) NOT NULL,
    "company_name" varchar(150) NOT NULL,
    "description" text NOT NULL,
    "employment_type" varchar(50) NOT NULL,
    "location" varchar(100) NOT NULL,
    "salary_range" varchar(100) NULL,
    "contact_email" varchar(100) NOT NULL,
    "application_url" varchar(255) NULL,
    "is_active" bool NOT NULL,
    "deadline" date NULL,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    CONSTRAINT "core_job_title_max_120" CHECK (LENGTH("title") <= 120)
);

-- Performans ve Filtreleme İndeksleri
CREATE INDEX "core_jobposting_poster_id_idx" ON "core_jobposting" ("poster_id");
CREATE INDEX "core_jobposting_is_active_created_at_idx" ON "core_jobposting" ("is_active", "created_at" DESC);
CREATE INDEX "core_jobposting_emp_type_active_idx" ON "core_jobposting" ("employment_type", "is_active");
CREATE INDEX "core_jobposting_location_idx" ON "core_jobposting" ("location");
CREATE INDEX "core_jobposting_deadline_idx" ON "core_jobposting" ("deadline");
```

##### Hedef Django ORM Model Tasarımı (`core/models.py`)

```python
from django.db import models
from django.db.models.functions import Length
from django.db.models.lookups import LessThanOrEqual
from django.utils import timezone


class JobPosting(models.Model):
    """
    Alumni Portal İş ve Staj İlanı Modeli (Django ORM).
    Mezunlar veya yöneticiler tarafından paylaşılan kariyer fırsatlarını yönetir.
    Çift dilli JSON sözlüğü (TR/EN) ve zengin filtreleme yeteneklerini destekler.
    """
    EMPLOYMENT_TYPES = [
        ('FULL_TIME', 'Tam Zamanlı'),
        ('PART_TIME', 'Yarı Zamanlı'),
        ('INTERNSHIP', 'Stajyer'),
        ('REMOTE', 'Uzaktan / Remote'),
        ('HYBRID', 'Hibrit'),
        ('CONTRACT', 'Sözleşmeli / Proje Bazlı'),
    ]

    poster = models.ForeignKey(
        'UserProfile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='job_postings',
        verbose_name="İlanı Veren Mezun/Yetkili"
    )
    title = models.CharField(max_length=120, db_index=True, verbose_name="Pozisyon Başlığı")
    company_name = models.CharField(max_length=150, db_index=True, verbose_name="Şirket / Kurum Adı")
    description = models.TextField(blank=True, verbose_name="İş Tanımı ve Aranan Nitelikler")
    employment_type = models.CharField(
        max_length=50,
        choices=EMPLOYMENT_TYPES,
        default='FULL_TIME',
        db_index=True,
        verbose_name="Çalışma Şekli"
    )
    location = models.CharField(max_length=100, db_index=True, blank=True, verbose_name="Lokasyon / Şehir")
    salary_range = models.CharField(max_length=100, blank=True, null=True, verbose_name="Maaş Skalası")
    contact_email = models.EmailField(max_length=100, verbose_name="İletişim / Başvuru E-postası")
    application_url = models.URLField(max_length=255, blank=True, null=True, verbose_name="Harici Başvuru URL")
    is_active = models.BooleanField(default=True, db_index=True, verbose_name="Yayında mı?")
    deadline = models.DateField(blank=True, null=True, db_index=True, verbose_name="Son Başvuru Tarihi")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Oluşturulma Tarihi")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Son Güncellenme Tarihi")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "İş / Staj İlanı"
        verbose_name_plural = "İş / Staj İlanları"
        indexes = [
            models.Index(fields=['is_active', '-created_at'], name='core_job_active_created_idx'),
            models.Index(fields=['employment_type', 'is_active'], name='core_job_type_active_idx'),
            models.Index(fields=['location', 'is_active'], name='core_job_loc_active_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("title"), 120),
                name="core_job_title_max_120",
            ),
        ]

    def __str__(self):
        return f"{self.title} @ {self.company_name} ({self.get_employment_type_display()})"

    @property
    def is_expired(self) -> bool:
        """İlanın son başvuru tarihinin geçip geçmediğini kontrol eder."""
        if self.deadline:
            return self.deadline < timezone.now().date()
        return False

    def to_dict(self):
        """
        Model örneğini hem Türkçe hem İngilizce alias destekli JSON sözlüğüne dönüştürür.
        Clean MVC / API standartları ile tam uyumludur.
        """
        deadline_str = self.deadline.strftime('%Y-%m-%d') if self.deadline else None
        created_str = self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        updated_str = self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None

        return {
            "id": self.id,
            "poster_id": self.poster_id,
            "ilan_sahibi_id": self.poster_id,
            "title": self.title,
            "baslik": self.title,
            "is_basligi": self.title,
            "company_name": self.company_name,
            "sirket": self.company_name,
            "sirket_adi": self.company_name,
            "description": self.description,
            "aciklama": self.description,
            "is_tanimi": self.description,
            "employment_type": self.employment_type,
            "employment_type_display": self.get_employment_type_display(),
            "is_tipi": self.employment_type,
            "calisma_sekli": self.get_employment_type_display(),
            "location": self.location,
            "konum": self.location,
            "sehir": self.location,
            "salary_range": self.salary_range,
            "maas_araligi": self.salary_range,
            "contact_email": self.contact_email,
            "iletisim_eposta": self.contact_email,
            "email": self.contact_email,
            "application_url": self.application_url,
            "basvuru_linki": self.application_url,
            "is_active": self.is_active,
            "aktif_mi": self.is_active,
            "yayinda_mi": self.is_active,
            "deadline": deadline_str,
            "son_basvuru_tarihi": deadline_str,
            "is_expired": self.is_expired,
            "suresi_doldu_mu": self.is_expired,
            "created_at": created_str,
            "olusturulma_tarihi": created_str,
            "updated_at": updated_str,
            "guncellenme_tarihi": updated_str,
        }
```

#### E. `core_application` (İş & Staj Başvuruları Tablosu - Faz 3 / Kariyer Portalı)

Mezun ve öğrencilerin yayınlanan iş veya staj ilanlarına yaptıkları başvuruları saklayan, başvuru durumunu ve adayın motivasyon/özgeçmiş bilgilerini yöneten ilişkisel modeldir. `core_jobposting` ve `core_userprofile` tablolarına Foreign Key ile bağlıdır. Bir adayın aynı ilana mükerrer başvuru yapması veritabanı kısıtı (`unique_together = ('job', 'applicant')`) ile engellenir.

##### Veri Sözlüğü (Data Dictionary)

| Alan Adı (DB) | Python ORM Tipi | SQL Tipi | Kısıtlar (Constraints) | Varsayılan Değer | Açıklama |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `BigAutoField` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | - | Tekil başvuru ID'si |
| `job_id` | `ForeignKey(JobPosting)` | `INTEGER` | `NOT NULL, ON DELETE CASCADE, db_index=True` | - | Başvurulan iş ilanı |
| `applicant_id` | `ForeignKey(UserProfile)` | `INTEGER` | `NOT NULL, ON DELETE CASCADE, db_index=True` | - | Başvuru yapan mezun/öğrenci |
| `cover_letter` | `TextField` | `TEXT` | `BLANK` | `""` | Ön yazı / Motivasyon mektubu |
| `resume_url` | `URLField(max_length=255)` | `VARCHAR(255)` | `NULL, BLANK` | `NULL` | Özgeçmiş / CV bağlantı linki |
| `status` | `CharField(max_length=30)` | `VARCHAR(30)` | `NOT NULL, db_index=True` | `'PENDING'` | Başvuru durumu (Beklemede, Kabul vs.) |
| `created_at` | `DateTimeField(auto_now_add=True)`| `DATETIME` | `NOT NULL` | `now()` | Başvuru tarihi |
| `updated_at` | `DateTimeField(auto_now=True)` | `DATETIME` | `NOT NULL` | `now()` | Son işlem / durum güncelleme tarihi |

##### Hedef SQL DDL Şeması (`SQLite` & `PostgreSQL` Uyumlu)

```sql
CREATE TABLE "core_application" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "job_id" integer NOT NULL REFERENCES "core_jobposting" ("id") DEFERRABLE INITIALLY DEFERRED,
    "applicant_id" integer NOT NULL REFERENCES "core_userprofile" ("id") DEFERRABLE INITIALLY DEFERRED,
    "cover_letter" text NOT NULL,
    "resume_url" varchar(255) NULL,
    "status" varchar(30) NOT NULL,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    CONSTRAINT "core_application_job_applicant_uniq" UNIQUE ("job_id", "applicant_id")
);

-- Performans ve İlişkisel Filtreleme İndeksleri
CREATE INDEX "core_application_job_id_idx" ON "core_application" ("job_id");
CREATE INDEX "core_application_applicant_id_idx" ON "core_application" ("applicant_id");
CREATE INDEX "core_application_status_created_idx" ON "core_application" ("status", "created_at" DESC);
CREATE INDEX "core_application_job_status_idx" ON "core_application" ("job_id", "status");
CREATE INDEX "core_application_user_status_idx" ON "core_application" ("applicant_id", "status");
```

##### Hedef Django ORM Model Tasarımı (`core/models.py`)

```python
class Application(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Beklemede'),
        ('IN_REVIEW', 'İncelemede'),
        ('ACCEPTED', 'Kabul Edildi'),
        ('REJECTED', 'Reddedildi'),
        ('WITHDRAWN', 'Geri Çekildi'),
    ]

    job = models.ForeignKey(
        'JobPosting',
        on_delete=models.CASCADE,
        related_name='applications',
        verbose_name="İş İlanı"
    )
    applicant = models.ForeignKey(
        'UserProfile',
        on_delete=models.CASCADE,
        related_name='applications',
        verbose_name="Başvuran Mezun/Öğrenci"
    )
    cover_letter = models.TextField(blank=True, default="", verbose_name="Ön Yazı / Motivasyon")
    resume_url = models.URLField(max_length=255, blank=True, null=True, verbose_name="Özgeçmiş / CV Linki")
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='PENDING',
        db_index=True,
        verbose_name="Başvuru Durumu"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Başvuru Tarihi")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Güncellenme Tarihi")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "İş / Staj Başvurusu"
        verbose_name_plural = "İş / Staj Başvuruları"
        unique_together = [('job', 'applicant')]
        indexes = [
            models.Index(fields=['status', '-created_at'], name='core_app_status_created_idx'),
            models.Index(fields=['job', 'status'], name='core_app_job_status_idx'),
            models.Index(fields=['applicant', 'status'], name='core_app_user_status_idx'),
        ]

    def __str__(self):
        return f"{self.applicant.name} -> {self.job.title} ({self.get_status_display()})"

    def to_dict(self):
        created_str = self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        updated_str = self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None

        return {
            "id": self.id,
            "job_id": self.job_id,
            "ilan_id": self.job_id,
            "job_title": self.job.title if hasattr(self, 'job') and self.job else None,
            "is_basligi": self.job.title if hasattr(self, 'job') and self.job else None,
            "company_name": self.job.company_name if hasattr(self, 'job') and self.job else None,
            "sirket": self.job.company_name if hasattr(self, 'job') and self.job else None,
            "applicant_id": self.applicant_id,
            "basvuran_id": self.applicant_id,
            "applicant_name": self.applicant.name if hasattr(self, 'applicant') and self.applicant else None,
            "basvuran_isim": self.applicant.name if hasattr(self, 'applicant') and self.applicant else None,
            "cover_letter": self.cover_letter,
            "on_yazi": self.cover_letter,
            "resume_url": self.resume_url,
            "cv_linki": self.resume_url,
            "status": self.status,
            "status_display": self.get_status_display(),
            "durum": self.status,
            "durum_aciklama": self.get_status_display(),
            "created_at": created_str,
            "basvuru_tarihi": created_str,
            "updated_at": updated_str,
            "guncellenme_tarihi": updated_str,
        }
```

---

### 4.3. Kimlik ve Rol Şeması

Django'nun kimlik altyapısı kullanılır; giriş bilgileri profil tablosunda saklanmaz. `AUTH_USER` aşağıda varsayılan Django kullanıcı tablosunu temsil eder; ORM ilişkisi `settings.AUTH_USER_MODEL` üzerinden kurulmuştur. Hesap–profil ve duyuru–sahip ilişkileri ile kişisel sayfalarda rol/sahiplik denetimi mevcuttur.

```mermaid
erDiagram
    AUTH_USER {
        int id PK
        string username UK
        string password "Django parola ozeti"
        boolean is_active
        boolean is_staff
        boolean is_superuser
    }
    AUTH_GROUP {
        int id PK
        string name UK "STUDENT, ALUMNI, ACADEMIC, ADMIN"
    }
    AUTH_USER_GROUPS {
        int id PK
        int user_id FK
        int group_id FK
    }
    CORE_USERPROFILE {
        int id PK "Mevcut profil ID korunur"
        int auth_user_id FK, UK "Mevcut, nullable"
    }
    AUTH_USER ||--o{ AUTH_USER_GROUPS : "uyelik"
    AUTH_GROUP ||--o{ AUTH_USER_GROUPS : "rol"
    AUTH_USER o|--o| CORE_USERPROFILE : "hesap ve profil bagi"
```

| Tablo / alan | Durum | Hedef kısıt ve davranış |
| :--- | :--- | :--- |
| Django `auth_user`, `auth_group`, kullanıcı–grup ve izin tabloları | Üyelik onayında topluluk grubu; yönetici kurulumunda `ADMIN` grubu ve panel izinleri hazırlanır. | Yönetim paneli izinleri ve kişisel sayfaların grup/sahiplik kuralları mevcuttur. |
| `core_userprofile.auth_user_id` | Mevcut; `0006_registration_accounts` ile eklendi. | `OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=SET_NULL)`; bir hesap en fazla bir profile bağlanır. Eski profil ID'leri korunur. |
| `core_userprofile.requested_role`, `membership_status` | Mevcut; `0006_registration_accounts` ile eklendi. | Rol talebi ve değerlendirme durumu; gerçek yetkinin kaynağı olan Django gruplarından ayrıdır. |
| `core_announcement.author_user_id` | Mevcut; `0007_announcement_owner` ile eklendi. | `ForeignKey(UserProfile, null=True, blank=True, on_delete=SET_NULL)`; duyuruyu oluşturan profili belirtir. Mevcut `author` birim/kişi etiketi olarak korunur. |
| `core_jobposting.poster_id` | Mevcut, nullable FK. | Şema korunur; yeni portal ilanında sahiplik sunucuda atanır. Eski `NULL` sahipli ilanlar yönetici kapsamındadır. |
| `core_application.applicant_id` | Mevcut, zorunlu FK. | Şema ve mevcut başvuru ilişkileri korunur; yeni başvuruda oturum profilinden atanır. |

Grup üyeliği **işlem türünü**, profil ilişkisi ise **hangi kayıt üzerinde işlem yapılabileceğini** belirler. Django model izinleri tek başına nesne sahipliğini doğrulamadığından Bölüm 3.6’daki kişisel servis politikaları ayrıca uygulanır. `auth_user_id` için OneToOne tekillik indeksi ve `author_user_id` için FK indeksi yeterlidir; ilk aşamada rol bilgisini profil tablosuna kopyalayan ek indeks/alan oluşturulmaz.

---

## 5. Veri Bütünlüğü, İndeksleme ve Kısıtlar (Constraints)

### 5.1. İndeksleme Stratejisi
1. **`core_userprofile`:**
   - `core_userprofile(created_at DESC)`: Kullanıcı listelemesindeki varsayılan sıralama için.
2. **`core_announcement`:**
   - `core_announcement(is_active)`: Sadece aktif duyuruların çekilmesi için (`WHERE is_active = True`).
   - `core_announcement(category)`: Kategori filtreleme sorgularının hızlandırılması için.
   - `core_announcement(created_at DESC)`: Sayfalama ve son duyuruların hızlı listelenmesi için.
3. **`core_jobposting`:**
   - `core_jobposting(is_active, created_at DESC)`: Aktif ilanların ana vitrinde kronolojik hızlı listelenmesi için bileşik indeks (composite index).
   - `core_jobposting(employment_type, is_active)`: Stajyer veya Tam Zamanlı pozisyonların anında filtrelenebilmesi için.
   - `core_jobposting(location, is_active)`: Şehir veya Remote/Hibrit arama filtrelerinin hızlandırılması için.
   - `core_jobposting(deadline)`: Süresi dolmuş ilanların arkaplan işleriyle otomatik taranıp arşivlenmesi için (`deadline < CURRENT_DATE`).
   - `core_jobposting(poster_id)`: Belirli bir mezunun yayınladığı ilanların hızlı listelenmesi için Foreign Key indeksi.
4. **`core_application`:**
   - `core_application(status, created_at DESC)`: Durum bazlı başvuru filtreleme ve kronolojik listeleme.
   - `core_application(job_id, status)`: Bir ilana yapılan başvuruları statüsüne göre hızla filtreleme (Nested query).
   - `core_application(applicant_id, status)`: Bir mezunun kendi başvurularını takip etmesi için (Nested query).
   - `core_application(job_id, applicant_id)`: Tekillik ve mükerrer başvuru engelleme (Unique index).

### 5.2. Veri Doğrulama (Validation Rules)
1. **Kullanıcı Modeli (`core_userprofile`):**
   - Kullanıcı adı en az 2 karakter olmalıdır.
   - Doğum tarihi geçerli takvim formatında (`YYYY-MM-DD`, `DD.MM.YYYY` vb.) olmalıdır.
   - Planlanan rol yönetiminde rol/grup, `is_staff`, `is_superuser` ve hesap–profil bağlantısı genel profil CRUD gövdesinden değiştirilemez. Türkçe/İngilizce alias kullanımı bu sınırı değiştirmez.
2. **Duyuru Modeli (`core_announcement`):**
   - Başlık boş olamaz ve en az 3 karakter olmalıdır.
   - İçerik boş olamaz ve en az 5 karakter olmalıdır.
3. **İş & Staj İlanı Modeli (`core_jobposting`):**
   - Pozisyon başlığı (`title`) zorunludur ve 3–120 karakter olmalıdır. SQLite ve PostgreSQL üst sınırı veritabanında da uygular.
   - Şirket / kurum adı (`company_name`) zorunludur ve en az 2 karakter olmalıdır.
   - Şehir (`location` veya isteklerde `city`) ve iş tanımı (`description`) isteğe bağlıdır. İş tanımı girilirse en az 10 karakter olmalıdır. Boş alanlar boş metin olarak saklanır.
   - Tam güncellemede (`PUT`) gönderilmeyen şehir ve iş tanımı boşaltılır. Kısmi güncellemede (`PATCH`) gönderilmeyen alanlar mevcut değerlerini korur.
   - Web formundan oluşturulan ilanlarda `is_active` varsayılan olarak `True` olur. Başvuru alabilmesi için ilanın ayrıca son başvuru tarihi geçmemiş olmalıdır.
   - Çalışma şekli (`employment_type`) tanımlı enum değerlerinden (`FULL_TIME`, `PART_TIME`, `INTERNSHIP`, `REMOTE`, `HYBRID`, `CONTRACT`) biri olmalıdır.
   - İletişim e-postası (`contact_email`) yeni ilan ve tam güncelleme için zorunludur. Servis e-posta adresi biçimini doğrular.
   - Başvuru adresi (`application_url`) eğer girilmişse geçerli `http://` veya `https://` protokolü içeren bir URL formatında olmalıdır.
   - Son başvuru tarihi (`deadline`) eğer girilmişse geçerli bir tarih olmalı; yeni ilan oluşturulurken geçmiş bir tarih girilemez (`deadline >= today`).
4. **Başvuru Modeli (`core_application`):**
   - Mükerrer Başvuru Yasağı: Bir öğrenci/mezun aynı ilana ikinci bir başvuru yapamaz (`job_id` + `applicant_id` tekildir). Bu kısıt `WITHDRAWN` dahil tüm durumlarda geçerlidir; geri çekme yeniden başvuru hakkı oluşturmaz.
   - İlan Durumu: Yalnızca aktif (`is_active=True`) ve süresi geçmemiş ilanlara yeni başvuru kabul edilir.
   - Durum Değerleri: `status` alanı yalnızca `PENDING`, `IN_REVIEW`, `ACCEPTED`, `REJECTED`, `WITHDRAWN` değerlerini alabilir.
   - CV Bağlantısı: `resume_url` eğer doldurulmuşsa geçerli `http://` veya `https://` protokolüne sahip olmalıdır.
   - Ön Yazı: `cover_letter` isteğe bağlıdır ancak en fazla 3000 karakter olabilir.

### 5.3. Başvuru Durum Geçişleri ve Yetkili Aktörler

Kişisel servis aşağıdaki aktör ve geçiş kurallarını transaction içinde uygular. Yönetim CRUD/API ve Admin geçerli durum değerlerini kontrol eden geniş yönetim akışlarını korur; bunlara aynı geçiş kısıtlarını uygulama işi ayrıdır.

| Başlangıç | Hedef | Yetkili aktör | Koşul |
| :--- | :--- | :--- | :--- |
| Yeni başvuru | `PENDING` | Aktif hesabına bağlı profili olan aday | Aktif ve süresi geçmemiş ilan; kendi adına, kendi ilanı dışında, mükerrer olmayan başvuru. İstemci başlangıç durumunu seçemez. |
| `PENDING` | `IN_REVIEW` | İlan sahibi mezun veya yönetici | İlgili ilan üzerindeki değerlendirme yetkisi doğrulanır. |
| `PENDING` / `IN_REVIEW` | `ACCEPTED` / `REJECTED` | İlan sahibi mezun veya yönetici | Aday kendi başvurusunu değerlendiremez; ilan sahibi yalnızca kendi ilanına gelenleri değerlendirebilir. |
| `PENDING` / `IN_REVIEW` | `WITHDRAWN` | Başvuruyu yapan aday | Yalnızca kendi başvurusunu geri çekebilir. |

`ACCEPTED`, `REJECTED` ve `WITHDRAWN` normal portal akışında son durumlardır. Aday yalnızca `PENDING` durumunda ön yazı/CV düzenleyebilir. İlanın kapanması yeni başvuruyu engeller; önceden alınmış başvurunun değerlendirilmesini veya izinli geri çekilmesini engellemez. Kişisel güncellemeler aynı transaction içinde satırı yeniden okur ve kilit ister. SQLite’da `select_for_update` satır kilidi sağlamaz; PostgreSQL üzerinde kilitleme ayrıca doğrulanmalıdır.

---

## 6. Veri Göçü (Data Migration) ve Veri Koruma Stratejisi

Yerel geliştirmede `env.example` şablonu SQLite’ı seçer ve uygulama `db.sqlite3` dosyasını kullanır. Docker Compose, Python 3.13 tabanlı web imajına PostgreSQL 16 ayarlarını ve `db` servis adresini verir. Web servisi başlarken migration’ları uygular.

> [!CAUTION]
> `db.sqlite3` dosyasındaki mevcut `core_userprofile` verileri kesinlikle silinmemeli veya üzerine yazılmamalıdır!

### Göç İlkeleri:
1. **Mevcut Veritabanı Yedeği:** Herhangi bir şema değişikliği öncesinde `db.sqlite3` dosyasının otomatik kopyası alınır (`db.sqlite3.backup`).
2. **Kademeli Django Migration:**
   - Yeni modeller `core/models/` veya `core/models.py` içerisine eklenir.
   - `python manage.py makemigrations core` komutu ile `0002_announcement.py` oluşturulur.
   - `python manage.py migrate core` ile tablo SQLite üzerine güvenle inşa edilir.
3. **In-Memory & ORM Birlikteliği (Dual-Engine / Backward Compatibility):**
   - Var olan testlerin (`test_announcements.py`, `test_in_memory_user.py`) çalışabilmesi için `announcement.py` ve `user.py` in-memory fonksiyonları korunacaktır.
   - Controller'lar veya Servisler bir anahtar parametre (`use_db=True` veya varsayılan ORM servisi) ile yönlendirilecek, böylece testler kırılmayacaktır.

### İş ilanı alanları migration’ı

[`0005_job_posting_field_rules.py`](./core/migrations/0005_job_posting_field_rules.py), `0004_application` üzerine uygulanır. `description` ve `location` boş bırakılabilir. `core_job_title_max_120` kısıtı, başlık sütunu `VARCHAR(120)` olarak daraltılmadan önce eklenir. 120 karakteri aşan bir eski başlık varsa migration durur ve kayıt metni korunur.

Yerel SQLite üzerinde uygulamadan önce ayrı bir yedek alındı. Migration sonrasında dört domain tablosundaki kayıtların ve yabancı anahtarların korunduğu doğrulandı. Yeni kurulumlarda ve mevcut şema yükseltmelerinde `python manage.py migrate` bu adımı da uygular.

### Kimlik ve Rol Yönetimine Geçiş (Planlanan)

1. Mevcut veritabanı yedeklenir; profil, ilan ve başvuru ID/ilişkileri karşılaştırma için kaydedilir. `seed --fresh` veri göçünde kullanılmaz.
2. `0006_registration_accounts` uygulandı: nullable `UserProfile.auth_user`, boş varsayılanlı `requested_role` ve `NONE` varsayılanlı `membership_status` eklendi. Öncesinde yedek alındı; 87 profil, 24 duyuru, 26 ilan ve 2 başvurunun önceki tüm alan değerleri ile FK bütünlüğü korundu. `0007_announcement_owner` ayrıca nullable duyuru sahipliği ekledi; bu adımda 88 profil, 24 duyuru, 26 ilan, 2 başvuru ve 2 hesabın önceki tüm alan değerleri ve FK bütünlüğü yedekle karşılaştırılarak korundu.
3. `STUDENT`, `ALUMNI`, `ACADEMIC`, `ADMIN` grupları ve gerekli izin eşlemeleri idempotent bir kurulum adımıyla hazırlanır. Genel seeder çalıştırmak kullanıcıya yönetici/superuser yetkisi vermez.
4. Eski profiller, doğrulanmış hesap eşleştirmesiyle bağlanır; isim, okul, doğum tarihi veya profil ID'sinden hesap/rol tahmin edilmez. Eşleştirilemeyen kayıtlar bağlantısız korunur; kullanıcı tarafından sahiplenilemez. Eski `author` metninden duyuru sahibi otomatik üretilmez.
5. Rol atama yalnızca yönetim akışında yapılır. Öğrencinin mezun olması gibi değişiklikler, aynı hesap ve profil korunarak doğrulanmış grup üyeliği güncellemesiyle yürütülür; ilan ve başvuru FK'leri değişmez. İlk yönetici hesabı açık bir yönetim kurulumuyla atanır.
6. Web/API politikaları devreye alındığında eski açık CRUD erişimi korunmaz; oturum ve yetki gereksinimleri uygulanır. Alan alias'ları ve kayıt ID'leri korunur. Eşleştirme sonrası tüm kayıtların ve ilişkilerin korunduğu kontrol edilir.

---

## 7. Adım Adım Veritabanı İnşa Reçetesi (Execution Roadmap)

Bu bölüm, bugün ve devamında yapacağımız işlemleri adım adım tarif eden operasyonel reçetedir:

```mermaid
flowchart TD
    Step1["Adım 1: Reçete (ddd.md)"] --> Step2["Adım 2: ORM Modelleri"]
    Step2 --> Step3["Adım 3: Migration'lar"]
    Step3 --> Step4["Adım 4: Servis Katmanı"]
    Step4 --> Step5["Adım 5: Controller & API"]
    Step5 --> Step6["Adım 6: Swagger Eşitleme"]
    Step6 --> Step7["Adım 7: Test ve Doğrulama"]
```

### Adım 1: Reçete ve Sözleşme Kabulü (`ddd.md`)
- [x] Mevcut SQLite veritabanı kayıtlarının incelenmesi (`core_userprofile` içindeki 20+ kayıt).
- [x] `model.py`, `announcement_model.py`, `user.py` ve `announcement.py` kodlarının incelenmesi.
- [x] Domain sınırlarının, ERD şemasının ve veri sözlüğünün `ddd.md` olarak dokümante edilmesi.

### Adım 2: Django ORM Modellerinin İnşası
- [x] `Announcement` modelinin Django ORM karşılığının (`core/models.py`) yazılması.
- [x] Alanlar: `title`, `content`, `author`, `category`, `is_active`, `created_at`.
- [x] Model metodları: `__str__`, `to_dict()`, Meta sıralama (`-created_at`).
- [x] `core/admin.py` eklenerek modellerin Django Admin paneline kaydedilmesi.

### Adım 3: Django Migration'larının Oluşturulması ve Uygulanması
- [x] Güvenlik kontrolü: `db.sqlite3` yedeğinin alınması (`db.sqlite3.backup`).
- [x] `python manage.py makemigrations core` çalıştırılarak `0002_announcement.py` oluşturulması.
- [x] `python manage.py migrate` çalıştırılarak `core_announcement` tablosunun veritabanına eklenmesi.
- [x] SQLite tablosunun ve alanlarının doğrulanması (PK, varchar, text, indexler).
- [x] `core_userprofile` içindeki 28 kaydın eksiksiz korunduğunun doğrulanması.

### Adım 4: Servis Katmanının Hibrit / Veritabanı Uyumlu Hale Getirilmesi
- [x] `Announcement` için veritabanı CRUD servis fonksiyonlarının yazılması (`core/services/announcement_service.py`).
- [x] Fonksiyonlar: `create_announcement`, `get_all_announcements`, `get_announcement_by_id`, `update_announcement`, `patch_announcement`, `delete_announcement`, `filter_announcements`, `count_announcements`.
- [x] Hem In-Memory hem de Veritabanı modunu destekleyecek şekilde hibrit uyarlanması.

### Adım 5: Controller, Web View ve REST API Köprülenmesi
- [x] `AnnouncementController` (Web HTML): Şablonu (`templates/announcements.html`) render ederken verileri veritabanından alması ve veritabanına kaydetmesi (`use_in_memory=False` varsayılan).
- [x] `ApiAnnouncementController` (REST API): JSON isteklerini veritabanı üzerinde gerçekleştirmesi (`use_in_memory=False` varsayılan).
- [x] `templates/announcements.html` arayüzünün Veritabanı (DB Connection) göstergeleriyle yenilenmesi.

### Adım 6: Swagger / OpenAPI 3.0 Dokümantasyon Güncellemesi
- [x] `swagger.json` içinde doğrudan ve kullanıcıya bağlı ilan rotalarının `POST`, `PUT` ve `PATCH` gövdeleri tanımlandı.
- [x] Başlık sınırı, zorunlu şirket ve e-posta alanları ile isteğe bağlı şehir ve açıklama belgelendi.
- [ ] Duyuru ve başvuru rotaları ile ilanların okuma ve silme işlemlerini Swagger kapsamına ekleme.

### Adım 7: Kapsamlı Test Doğrulaması
- [x] Announcement ORM modeli birim testlerinin eklenmesi (`core/tests.py`).
- [x] Database Factory ve Seeder mimarisinin kurulması (`core/database/`).
- [x] Idempotent Seeder ve `python manage.py seed` yönetim komutunun test edilmesi.
- [x] Announcement Web & REST API veritabanı entegrasyon testleri (`AnnouncementDatabaseCrudTestCase`).
- [x] İlan alan kuralları, genel 404 sayfası, 5xx guardian ve istek logger’ı dahil 116 testin başarıyla geçmesi.

### Adım 8: Kariyer & İş İlanları Tablosunun İnşası (`JobPosting`)
- [x] `JobPosting` ORM modelinin `core/models.py` içerisine eklenmesi (`title`, `company_name`, `description`, `employment_type`, `location`, `salary_range`, `contact_email`, `application_url`, `is_active`, `deadline`, `poster_id`).
- [x] `python manage.py makemigrations core` çalıştırılarak `0003_jobposting.py` migration dosyasının oluşturulması.
- [x] `python manage.py migrate core` komutu ile `core_jobposting` tablosunun veritabanına eklenmesi.
- [x] `core/admin.py` içerisine `JobPostingAdmin` kaydının yapılması (arama, filtreleme ve tarih hiyerarşisi ile).
- [x] `JobPostingService` servis katmanının (`core/services/job_posting_service.py`) yazılması (aktif ilanlar, son başvuru tarihi filtreleme, CRUD).
- [x] `JobPostingController` (Web HTML) ve `ApiJobPostingController` (REST API) Doğrudan (Direct) ve İç İçe (Nested: `/users/<id>/jobs/`) denetleyicilerinin yazılması.
- [x] `JobPostingFactory` ve `JobPostingSeeder` sınıflarının geliştirilmesi (`python manage.py seed --jobs 15`).
- [x] Kariyer ve iş ilanı birim ve doğrudan/iç içe rota entegrasyon testlerinin yazılması (`JobPostingModelTestCase`, `JobPostingRoutesTestCase`).
- [x] `0005_job_posting_field_rules.py` ile başlık üst sınırının 120 karaktere indirilmesi ve şehir ile iş tanımının isteğe bağlı yapılması. Migration, sütunu daraltmadan önce başlık uzunluğunu kontrol eder ve sınırı aşan kayıt varsa işlemi durdurur.

### Adım 9: Başvuru Yönetimi Tablosu & Doğrudan/İç İçe Rotaların İnşası (`Application`)
- [x] `Application` ORM modelinin `core/models.py` içerisine eklenmesi (`job`, `applicant`, `cover_letter`, `resume_url`, `status`, `unique_together`).
- [x] `python manage.py makemigrations core --name application` çalıştırılarak `0004_application.py` migration dosyasının oluşturulması.
- [x] `python manage.py migrate core` komutu ile `core_application` tablosunun veritabanına eklenmesi.
- [x] `core/admin.py` içerisine `ApplicationAdmin` kaydının yapılması (arama, filtreleme ve durum takibi ile).
- [x] `ApplicationService` servis katmanının (`core/services/application_service.py`) yazılması (mükerrer başvuru engeli, durum güncelleme, CRUD).
- [x] `ApplicationController` (Web HTML) ve `ApiApplicationController` (REST API) Doğrudan (`/applications/`, `/api/applications/`) ve İlişkisel (`/jobs/<id>/applications/`, `/users/<id>/applications/`) rotalarının tanımlanması.
- [x] Başvuru yönetimi birim ve doğrudan/iç içe rota entegrasyon testlerinin yazılması.

### Adım 10: Kimlik Doğrulama ve Rol Bazlı Yetkilendirme

- [x] Mevcut kullanıcı modeli ve Auth/RBAC eksiklerinin belgelenmesi; öğrenci, mezun, akademisyen, yönetici ve ziyaretçi kapsamının tanımlanması.
- [x] Rol/yetki matrisi, kayıt sahipliği, hedef kimlik şeması ve başvuru durum geçişlerinin dokümante edilmesi.
- [x] Web kayıt, e-posta ile giriş, POST ile çıkış ve oturum gerektiren hesap ekranının kurulması; bu akışlarda CSRF denetimi.
- [x] Nullable hesap–profil ilişkisi ve üyelik talebi alanlarının `0006` ile veri kaybı olmadan eklenmesi; yeni hesabın kendi profiliyle atomik oluşturulması.
- [x] Yetkili yönetici için Admin üyelik onay/red işlemleri; onayda istenen topluluk grubunun eklenmesi.
- [x] Türkçe yönetim paneli, kullanıcı/rol yönetimi, sınırlı `ADMIN` izinleri ve `create_portal_admin` komutu.
- [x] Session ile çalışan mevcut CRUD/API rotalarına kimlik ve CSRF politikasının uygulanması; Web `302`, API `401` ve JSON CSRF `403` yanıtları.
- [x] Nullable duyuru–yazar ilişkisinin `0007` ile eklenmesi; eski yazar metinlerinden sahiplik tahmin edilmemesi.
- [ ] Eski profillerin doğrulanmış hesaplara bağlanması.
- [ ] Django gruplarının ve izinlerinin idempotent kurulması; yönetici tarafından rol atama/kaldırma akışının hazırlanması.
- [x] Kişisel sayfalarda aktör, grup, nesne sahipliği ve oturumdan sahiplik atama; genel yönetim Web/API rotaları ve alias’larının yöneticiyle sınırlandırılması.
- [x] Üye listelerinde aktif içerik, süresi dolmamış ilan, sınırlı profil çıktısı; kişisel başvuru sorgularında sahiplik kapsamı.
- [ ] Başvuru durum geçişleri, kendi ilanına başvuru yasağı ve eşzamanlı güncellemelerin transaction içinde doğrulanması; yönetim işlemlerine aynı domain kurallarının uygulanması.
- [ ] Hesap devre dışı bırakma, ilanı yayından kaldırma ve ilişkili kayıtların fiziksel silinmesini engelleyen servis kurallarının kurulması.
- [ ] Rol bazlı demo hesaplarının hazırlanması; matris, birden fazla rol, yetkisiz erişim ve veri koruma testlerinin tamamlanması.
- [x] Swagger'a session/CSRF gereksinimleri ile `401`/`403` yanıtlarının eklenmesi; değişen erişim sözleşmesinin README'ye işlenmesi.
- [x] Swagger’da iş API’lerinin yöneticiyle sınırlandırılması ve rol kaynaklı JSON `403` sözleşmesi.

---

## 8. Database Factory & Seeder Mimarisi

Sistemde geliştirme, demo ve test ortamlarında tutarlı, gerçekçi ve tekrar çalıştırılabilir veri üretmek üzere **Factory ve Seeder Mimarisi** kurulmuştur:

```text
core/database/
├── base.py                   # BaseFactory[T] ve BaseSeeder soyut sınıfları
├── data_pools.py             # Zengin Türkçe isim, soyisim, şehir, okul, duyuru ve kariyer havuzları
├── factories/
│   ├── user_factory.py       # UserProfileFactory (build, create, create_batch)
│   ├── announcement_factory.py # AnnouncementFactory (build, create, create_batch)
│   ├── job_posting_factory.py # JobPostingFactory (build, create, create_batch - Faz 3)
│   └── application_factory.py # ApplicationFactory (build, create, create_batch - Faz 3)
├── seeders/
│   ├── user_seeder.py        # UserProfileSeeder (Sabit çekirdek + dinamik profiller)
│   ├── announcement_seeder.py # AnnouncementSeeder (Kurumsal şablonlar + dinamik duyurular)
│   ├── job_posting_seeder.py # JobPostingSeeder (Kariyer fırsatları + staj ilanları - Faz 3)
│   └── database_seeder.py    # Master Seeder (Orkestratör & Transaction yönetimi)
└── __init__.py
```

### CLI Kullanımı (`seed` komutu):
```bash
# Varsayılan tohumlama (10 kullanıcı, 5 duyuru - İdempotent)
python manage.py seed

# Özel adetlerle tohumlama (Kullanıcı, Duyuru ve İş İlanı)
python manage.py seed --users 25 --announcements 10 --jobs 15

# Sıfırlayarak baştan temiz tohumlama
python manage.py seed --fresh --no-input

# Deterministik (tekrarlanabilir) tohumlama
python manage.py seed --seed 42
```

### Rol Bazlı Demo Verileri (Planlanan)

Mevcut `UserProfileFactory` ve `UserProfileSeeder` yalnızca profil oluşturur; giriş hesabı veya rol üretmez. Kimlik yönetimi eklendiğinde örnek veri seti aşağıdaki senaryoları kapsamalıdır. Henüz rol seçen bir CLI parametresi yoktur.

| Senaryo | Beklenen veri ve kontrol |
| :--- | :--- |
| Öğrenci | Bağlı aktif hesap, `STUDENT` grubu ve kendisine ait başvurular. |
| Mezun | `ALUMNI` grubu, kendisine ait ilan ve bu ilana başka adaylardan gelen başvurular. |
| Akademisyen | `ACADEMIC` grubu ve `author_user` ile kendisine bağlı duyuru. |
| Yönetici | Yalnızca açıkça seçilen geliştirme/test kurulumunda `ADMIN` grubu; otomatik superuser ataması yok. |
| Birden fazla rol | `ALUMNI` + `ACADEMIC`; hem kendi ilanını hem kendi duyurusunu yönetebilme. |
| Bağlantısız profil / pasif hesap | Bağlantısız profil üzerinden kişisel işlem ve pasif hesaba korumalı erişim verilmez. |
| Rolü olmayan / onay bekleyen aktif hesap | Güvenli okuma, kendi profil/şifre ve bağlı profille kendi adına başvuru; yayınlama/yönetim yetkisi verilmez. |

---

## 9. Doğrulama ve Kalite Kriterleri (Acceptance Checklist)

Önceki 209 teste eklenen 8 temel erişim testiyle toplam **217 test geçti**. Eski CRUD testleri gerçek yönetici oturumlarıyla çalışır; kişisel testler aday/mezun/akademisyen hesaplarının erişimini, sahipliği ve gizliliği doğrular. PostgreSQL eşzamanlılık testi ve yönetici akışlarına ortak geçiş kısıtları ayrıca planlanmaktadır.

Mailtrap Sandbox entegrasyonu için eklenen 19 adaptör/bildirim testiyle **236 test geçti**. Parola sıfırlama için eklenen 20 testle paket **256 testi**, Cloudinary için eklenen 20 testle güncel paket **276 testi** başarıyla tamamladı. Gerçek sağlayıcı bağlantıları bu otomatik testlerin dışında `send_test_email` ve `test_cloudinary` komutlarıyla doğrulanır.

| Kriter | Açıklama | Durum |
| :--- | :--- | :--- |
| **Veri Korunumu** | `0005` sonrasında kayıtlar ve yabancı anahtarlar korundu mu? | ✅ **Dört domain tablosu SQLite üzerinde doğrulandı** |
| **Duyuru Tablosu** | `core_announcement` tablosu SQLite'da başarıyla oluştu mu? | ✅ **Oluşturuldu** |
| **İş İlanı Tablosu** | 120 karakterlik başlık sınırı ve isteğe bağlı alanlar uygulandı mı? | ✅ **`0005_job_posting_field_rules.py` yerel SQLite’a uygulandı** |
| **Başvuru Tablosu** | `core_application` tablosu SQLite'da başarıyla oluştu mu? | ✅ **Oluşturuldu (`0004_application.py` uygulandı)** |
| **Doğrudan & İç İçe Rotalar** | Direct (`/applications/`) ve Nested (`/jobs/<id>/applications/`, `/users/<id>/applications/`) rotalar tamam mı? | ✅ **Tanımlandı & Test Edildi** |
| **Model Uyumu** | Alan isimleri ve validasyon kuralları domain ile birebir örtüşüyor mu? | ✅ **Birebir Uyumlu (TR/EN alias destekli)** |
| **Admin Entegrasyonu** | Modeller Django Admin panelinde görüntülenebiliyor mu? | ✅ **Kayıt Edildi (`core/admin.py`)** |
| **Factory & Seeder** | Modüler, tip güvenli ve idempotent Seeder mimarisi kuruldu mu? | ✅ **Kuruldu (`core/database/`)** |
| **Tekrar Çalışabilirlik** | Seeder defalarca çalıştırıldığında mükerrer kayıt üretiyor mu? | ✅ **%100 İdempotent (Duplicate Önleme)** |
| **CRUD İşlemleri** | Hem Web hem API üzerinden Duyuru, İlan ve Başvuru işlemleri çalışıyor mu? | ✅ **Aktif (Veritabanı / DB Connection)** |
| **Kalıcılık Testi** | Sunucu kapatılıp açıldığında girilen veriler veritabanında kalıyor mu? | ✅ **Kalıcı (SQLite & PostgreSQL ACID)** |
| **Dokümantasyon** | İlan oluşturma ve güncelleme şemaları Swagger’da tanımlı mı? | ✅ **Doğrudan ve kullanıcıya bağlı rotalar belgelendi** |
| **HTTP Hata Yönetimi** | Web ve API yanıtlarında 404 ile 5xx davranışları doğrulandı mı? | ✅ **Ortak web sayfaları, API JSON yanıtları ve durum kodları test edildi** |
| **Regresyon Güvencesi** | Tüm birim ve entegrasyon testleri başarıyla geçiyor mu? | ✅ **276 test geçti; kayıt/üyelik, auth/CSRF, yönetim paneli, navigasyon, Mailtrap, parola sıfırlama ve Cloudinary testleri dahil** |

### Rol ve Yetki Kabul Kriterleri

| Kriter | Beklenen doğrulama | Durum |
| :--- | :--- | :--- |
| Hesap–profil ayrımı | Profil CRUD işlemi giriş hesabı/rol üretmez; register hesabı ve yeni profili birlikte oluşturur; bir hesap en fazla bir profile bağlıdır. | Doğrulandı |
| Kayıt ve üyelik onayı | Yinelenen e-posta, şifre kuralları, CSRF, yetkisiz yönetici rolü seçimi ve onay/red işlemleri doğrulanır. | Doğrulandı |
| Rol matrisi | Her rolün izinli ve yasak işlemleri; oturumsuz, pasif, rolsüz ve birden fazla rol senaryoları doğrulanır. | Kişisel Web ve yönetim API erişimi doğrulandı |
| Kayıt sahipliği | Başka profil/ilan/duyuru/başvuru ID'si kullanılarak doğrudan veya iç içe rotadan işlem yapılamaz. | Kişisel akışlar doğrulandı |
| Yetki yükseltme engeli | Profil/ilan/başvuru gövdelerindeki sahiplik ve rol alanları ile TR/EN alias'ları yetki kazandırmaz. | Kişisel formlar doğrulandı |
| Başvuru yaşam döngüsü | Kendini kabul etme, kendi ilanına başvurma, izinsiz durum geçişi ve geri çekme sonrası mükerrer başvuru reddedilir. | Kişisel akışlar doğrulandı; PostgreSQL eşzamanlılık testi bekliyor |
| Alan bazlı erişim | Aday başkasının CV'sini göremez; ilan sahibi adayın CV'sini değiştiremez; rehber doğum tarihi içermez. | Doğrulandı |
| Kanal tutarlılığı | Web, API, tüm rota alias'ları ve yönetim akışları aynı domain politikalarını uygular. | Yönetim CRUD erişimi sınırlı; ortak durum kuralları planlandı |
| Eski veriler | Migration ve eşleştirme sonrası profil ID'leri, duyuru metinleri, ilanlar ve başvurular korunur; bağlantısız kayıtlara yetki verilmez. | 0007 kayıt koruması doğrulandı; eski hesap eşleştirmesi bekliyor |
| Oturum ve CSRF sözleşmesi | Oturumsuz API isteğinde JSON `401`, Web'de giriş yönlendirmesi; eksik/geçersiz CSRF ile API isteğinde JSON `403`. | Doğrulandı |
| Rol/sahiplik sözleşmesi | Rol/profil eksikliği `403`; kişisel kapsam dışı kayıt `404`. | Doğrulandı |

---

## 10. HTTP Hata Yanıtları ve İstek Kayıtları

[`core/middleware.py`](./core/middleware.py) web ve API yanıtlarına ortak hata davranışı uygular. Middleware’ler [`core/settings.py`](./core/settings.py) içinde kayıtlıdır.

| Middleware | Yanıt davranışı |
| :--- | :--- |
| `AuthMiddleware` | Açıkça public işaretlenmeyen view'larda aktif oturum ister. Web'i girişe yönlendirir; API'ye JSON `401` döndürür. Korumalı yanıtları `no-store` yapar. |
| `handle_not_found` | Bilinmeyen web rotaları ve bulunamayan kayıtlar `templates/404.html` ile aynı URL’de HTTP `404` gösterir. Tanımsız API rotaları `{"status":"error","message":"İstenen API adresi bulunamadı."}` döndürür. Tanımlı API rotalarında kayda özgü JSON hata yanıtı korunur. |
| `guard_server_errors` | Django’dan dönen `500–599` yanıtlarının durum kodunu korur. Web için `templates/server_error.html`, API için `{"status":"error","message":"Sunucu isteği şu anda işleyemiyor."}` kullanılır. Yanıta `no-store` eklenir ve varsa `Retry-After` başlığı korunur. |
| `log_requests` | İstek zincirinin dışından son yanıtı kaydeder. Terminalde `time`, `method`, `route`, `res.type` ve `duration` başlıkları ilk satırda, değerler ikinci satırda gösterilir. Süre milisaniye cinsindendir. |

Bir ilan veya başvuru bulunamadığında ya da iç içe rotadaki üst kayıtla eşleşmediğinde web controller’ı `Http404` üretir. Bu yanıt, ortak web 404 sayfasından geçer.

5xx istek kayıtları `ERROR` seviyesinde terminale ve `logs/error.logs` dosyasına eklenir. Dosya çalışma zamanında oluşturulur. `logs/` dizini Git ve Docker derleme bağlamı dışında tutulur.

### Kimlik ve Yetki Hataları

| Durum | Web | REST API |
| :--- | :--- | :--- |
| Korumalı işlemde oturum yok | Giriş sayfasına yönlendirme | HTTP `401`, ortak JSON hata biçimi |
| Aktif oturum var; rol veya gerekli hesap–profil bağı uygun değil | HTTP `403` | Yönetici rolü yoksa JSON `403` |
| Kişisel sorgu kapsamında kayıt yok / başka hesabın kaydı | HTTP `404` | Yönetici rolü yoksa JSON `403`; yönetici sorgusunda olmayan kayıt `404` |
| Kayıt yok veya iç içe rotadaki üst kayıtla eşleşmiyor | Mevcut HTTP `404` sayfası | HTTP `404`, ortak JSON hata biçimi |

Oturum kontrolü, veri döndürülmeden middleware'de yapılır. Oturumsuz Web yönlendirmesi, API `401` ve CSRF kaynaklı JSON `403` uygulanmıştır. Rol eksikliği `403`; kişisel kapsam dışındaki kayıt `404` döndürür. `401`/`403` yanıtları 5xx guardian tarafından sunucu hatasına çevrilmez; mevcut logger durum kodlarını kaydetmeye devam eder.

---

## 11. Kayıt ve Üyelik Akışı

`GET /register/` formu gösterir; `POST /register/` doğrulamadan sonra Django hesabını ve kendisine bağlı yeni profili tek transaction'da oluşturur. Hata varsa hiçbir kısmi kayıt kalmaz; form HTTP `400` ile alan hatalarını gösterir. Başarıda kullanıcıya oturum açılır ve `/account/` adresine yönlendirilir. Form yenileme ikinci hesap oluşturmaz. İşlemler `core/forms.py`, `core/services/registration_service.py` ve `core/controllers/auth_controller.py` arasında ayrılmıştır.

| Alan | Davranış |
| :--- | :--- |
| Ad soyad | Zorunlu; 2–150 karakter. |
| E-posta | Zorunlu; geçerli biçim, en fazla 150 karakter; küçük harfe normalize edilir ve büyük/küçük harften bağımsız tekillik kontrol edilir. Django'nun tekil `username` alanı da aynı normalize adresi tutar. |
| Doğum tarihi | Zorunlu; geçerli tarih, gelecekte olamaz. |
| Şehir / üniversite | Zorunlu; şehir 1–100, üniversite 2–200 karakter. |
| Üyelik türü | `STUDENT`, `ALUMNI`, `ACADEMIC` seçeneklerinden biri; `ADMIN` kayıttan seçilemez. |
| Şifre / şifre tekrar | Eşleşmeli; Django şifre doğrulayıcıları uygulanır. Şifre hash olarak saklanır, hatalı formda tekrar gösterilmez. Göster/gizle düğmesi bulunur. |

Yeni hesap aktiftir; profil `PENDING` durumundadır ve kullanıcıya otomatik grup/izin verilmez. E-posta doğrulama mesajı gönderilmez. Yönetici `/admin/core/userprofile/` ekranındaki onay/red eylemleriyle talebi değerlendirir; `core.approve_membership` izni gereklidir. Onay, istenen topluluk grubunu ekler; red gruba üyelik eklemez. Onaylanmış veya reddedilmiş talepler bu eylemlerle yeniden değerlendirilemez.

Mailtrap etkinse `register_account`, hesap ve profil transaction'ı commit edildikten sonra `notification_service.send_welcome_email` çağrısını tetikler. Türkçe metin/HTML hoş geldin mesajı Sandbox kutusuna gönderilir; bu bildirim e-posta doğrulaması veya rol onayı sağlamaz. Transaction geri alınırsa callback çalışmaz. Sağlayıcı hatası mevcut hesap/profil kaydını geri almaz ve kullanıcıya gönderim başarılıymış gibi mesaj verilmez.

`/login/` e-posta ve şifreyle oturum açar, `/logout/` yalnızca CSRF korumalı POST kabul eder. `/account/` yalnızca oturumdaki hesabın profilini ve üyelik durumunu gösterir. Kişisel sayfalarda rol/sahiplik; genel CRUD ve iş API’lerinde yönetici denetimi uygulanır.

---

## 12. Auth Middleware ve Erişim Sözleşmesi

`core.middleware.AuthMiddleware`, Django `LoginRequiredMiddleware` sınıfını temel alır. `AuthenticationMiddleware` hesabı yükler; auth middleware oturumu kontrol eder; ardından `CsrfViewMiddleware` değişiklik yapan isteği doğrular. Middleware yeni migration veya veri dönüşümü gerektirmez.

| Kapsam | Mevcut davranış |
| :--- | :--- |
| `/`, `/about`, `/about/`, `/register/`, `/login/` | Public view'lar `login_not_required` ile işaretlidir; giriş/kayıt döngüsü oluşmaz. |
| Sağlık kontrolü, demo ve Swagger view'ları | Public; aynı view'a bağlı slash'lı/slash'sız alias'lar da aynı politikayı kullanır. |
| Profil, duyuru, ilan, başvuru ve hesap rotaları | Aktif oturum gerektirir. Web yanıtı `/login/?next=...` adresine yönlendirir; yol ve sorgu parametreleri korunur. |
| Korumalı `/api/` rotaları | Oturumsuz istekte JSON `401`; HTML veya giriş yönlendirmesi döndürülmez. |
| Admin | View'ın kendi `admin:login` adresi ve Django staff/izin kontrolleri korunur. |
| Bilinmeyen rota | URL çözümlenmediğinde auth view kontrolü çalışmaz; mevcut `404` davranışı korunur. |

Oturum kontrolü doğrudan/iç içe tüm rota alias'larında ve tüm HTTP yöntemlerinde çalışır. Yeni view varsayılan olarak korumalıdır; URL prefix'i, query parametresi veya gönderilen kullanıcı ID'si public erişim sağlamaz. Statik dosyalar normal statik dosya sunucusundan servis edilir.

Eski `csrf_exempt` işaretleri kaldırılmıştır. Web formları CSRF token taşır; kullanıcı sayfasındaki JSON istekleri ve aynı origin Swagger çağrıları `X-CSRFToken` gönderir. API CSRF hatası `core.middleware.csrf_failure` üzerinden JSON `403` döner. Form gövdeleri, CSRF katmanının multipart veriyi okuyabilmesi dikkate alınarak ayrıştırılır. GET ile veri değiştiren açık kullanıcı/başvuru rotaları `405` döndürür.

Korumalı yanıtlar `no-store` ile önbellekten korunur. Devre dışı bırakılmış veya kapatılmış oturum yeniden korumalı kaynağa erişemez. Middleware iş API’lerinde yönetici rolünü kontrol eder. Kişisel Web işlemleri servis katmanında grup ve kayıt sahipliği doğrular; onay bekleyen aktif hesaplar güvenli okuma, profil/güvenlik ve kendi adına başvuru işlemlerine erişebilir. Yayınlama ve yönetim için grup/sahiplik denetimi korunur.



---

## 13. Yönetim Paneli ve ADMIN Rolü

`core.admin_site.AlumniAdminSite`, `/admin/` için özel bir Türkçe yönetim ana ekranı sunar. Profil, duyuru, ilan ve başvuru sayıları; üyelik onay kuyruğu; kullanıcı/rol ve içerik yönetimi bağlantıları yer alır. Ana ekrandaki üyelik işlemleri POST ve CSRF denetimiyle çalışır ve yönetim günlüğüne kaydedilir.

`core.services.admin_service` içindeki rol denetimi aktif hesap, staff işareti ve `ADMIN` grubunu birlikte ister. Teknik superuser hesapları da erişebilir. `ensure_admin_group()` domain modellerinin yönetim izinleriyle üyelik onayını ve `auth.user` görüntüleme/ekleme/değiştirme izinlerini hazırlar; ham izin/grup yönetimi veya kullanıcı silme izni vermez.

Yönetici rolü hesap listesindeki eylemlerden atanıp kaldırılır; üyelik rolleri mevcut onay akışını kullanır. Son aktif yöneticiyi kaldırma veya devre dışı bırakma engellenir. Kullanıcı formları ham grup, izin, staff ve superuser alanlarını düzenlemeye açmaz; teknik superuser hesapları günlük portal yöneticilerinden gizlenir. Portal menüsündeki yönetim bağlantısı aynı rol denetimini kullanır.

İlk/yeni yönetici `python manage.py create_portal_admin --username admin` ile oluşturulur. Şifre iki kez sorulur; mevcut kullanıcı adı varsa işlem durur. Gerçek `ADMIN` grubu atanır, superuser yetkisi verilmez. Şifreler dokümantasyona veya kaynak dosyalara kaydedilmez. Yönetici hesabının çalışması için hayali okul/doğum tarihi içeren bir profil oluşturulmaz.

Bu panel mevcut Django Auth tablolarını kullanır ve yeni migration gerektirmez. Genel yönetim CRUD rotaları yönetici gerektirir; üyeler ayrı okuma ve kişisel sayfaları kullanır.


---

## 14. Dinamik Navigasyon

`core/services/navigation_service.py`, gerçek Django grup üyelikleri ve aktif hesap durumundan `navigation_items`, `footer_navigation_items`, `portal_cards` ve `portal_primary_action` üretir. `core.context_processors.portal_access` bu verileri şablonlara aktarır. Ana sayfa ile iç sayfalar aynı menü partial'larını kullanır; roller şablonlarda tekrar tanımlanmaz.

| Kullanıcı | Menü kapsamı |
| :--- | :--- |
| Ziyaretçi | Ana sayfa, Hakkımızda, Kayıt ol, Giriş yap. |
| Aktif fakat topluluk rolü olmayan hesap | Ana sayfa, Mezunlar, Duyurular, İş ilanları, Hakkımızda, Hesabım, POST Çıkış yap; bağlı profili varsa Başvurularım. |
| Öğrenci | Ortak oturum menüsüne Mezunlar, Duyurular, İş ilanları ve kişisel Başvurularım eklenir. |
| Mezun | Öğrenci gezinmesine kişisel İlanlarım eklenir. |
| Akademisyen | Temel oturum menüsüne Duyurularım eklenir; bağlı profil ile Başvurularım da kullanılabilir. |
| Yönetici | Ortak oturum menüsüne üye modülleri, global Başvurular ve Yönetim paneli; alt menüye API belgeleri eklenir. |

Kişisel ilan/başvuru/duyuru bağlantıları `/account/` altındaki sabit adresleri kullanır; sahiplik oturumdaki hesabın profilinden belirlenir. Profil eşleşmesi olmayan hesaplarda bu bağlantılar gizlenir. Temel okuma ve Başvurularım bağlantıları grup/onay gerektirmez. `requested_role` alanı yayınlama/yönetim menülerini açmaz; bilinmeyen gruplar ek yetki sağlamaz. Çoklu topluluk rolleri tekrarsız birleşir; yönetici menüsü global yönetim bağlantılarına öncelik verir. Yönetici erişimi mevcut aktif hesap + staff + ADMIN/superuser kuralını kullanır.

Görünür menü öğelerinin uygun olanları ana sayfa bölüm kartlarına dönüşür. Ziyaretçide ana eylem kayıt, aktif hesapta ilanlar, yöneticide yönetim panelidir. Aktif sayfa kişisel/iç içe rotalar dahil `aria-current` ile gösterilir; çıkış formu CSRF korumalı POST kullanır. Menüdeki API belgeleri bağlantısı yöneticilere görünür; mevcut public dokümantasyon rotası korunur.

Navigasyon salt okunurdur; grup/rol atamaz ve veritabanı migration'ı gerektirmez. Menü filtreleme, sunucu yetkilendirmesinin yerine geçmez. 14 yeni test ziyaretçi, onay bekleyen, öğrenci, mezun, akademisyen, yönetici, çoklu rol, profil eksikliği, rol değişimi, kişisel URL'ler ve aktif sayfa davranışlarını doğrular.


## 15. Kullanıcıya Özel Sayfalar

Kişisel işlemleri `core/controllers/user_space_controller.py`, alan doğrulamasını `core/account_forms.py`, rol ve sahiplik kurallarını `core/services/user_space_service.py` yürütür. `account_navigation`, gerçek grup üyeliklerine göre hesap sekmelerini üretir. Şablonlar `templates/account/` ve `templates/portal/` altındadır; ortak `account.css` mobilde tek sütuna geçer.

| Rota | İşlem ve yetki |
| --- | --- |
| `/account/` | Aktif hesap: kendi profil/üyelik durumu ve rolüne uygun istatistikler. |
| `/account/profile/` | GET/POST; yalnızca ad, doğum tarihi, şehir ve okul. Profil yoksa hesaba yeni profil bağlanır. |
| `/account/security/` | GET/POST; mevcut şifre ve Django parola doğrulaması; oturum korunur. |
| `/account/applications/` ve `/<id>/` | Bağlı profili olan aktif hesap: kendi liste/detayı; PENDING CV/ön yazı düzenleme; PENDING/IN_REVIEW geri çekme. |
| `/jobs/<id>/apply/` | Bağlı profili olan aktif hesap: açık ilana kendi adına zorunlu PENDING başvuru. |
| `/account/jobs/`, `/create/`, `/<id>/edit/` | ALUMNI: yalnızca kendi ilanları. |
| `/account/jobs/<id>/close/` | POST; yayından kaldırma, başvurular korunur. |
| `/account/jobs/<id>/applications/` ve `/<application_id>/review/` | İlan sahibi: başvuranın CV/ön yazısını okur; POST ile inceleme/kabul/red yapar. |
| `/account/announcements/`, `/create/`, `/<id>/edit/`, `/<id>/archive/` | ACADEMIC: gerçek author_user FK’sine bağlı duyuruları oluşturur/düzenler; POST arşivleme. |

Başka sahibin ID’si kişisel sorguda bulunmaz ve `404` döner. Rol veya gerekli profil yoksa `403` döner. Eski kişisel nested GET rotaları aynı kayıt sahipliğiyle yeni sayfalara yönlenir. Eski Web yazma işlemleri ve tüm iş API alias’ları yalnızca yöneticiye açıktır. Üye rehberinde doğum tarihi ve hesap bilgisi; başka adaylara ait başvurularda CV/ön yazı gösterilmez.

`0007_announcement_owner` eski duyurulara otomatik sahip atamaz. Akademisyen kendi adı `author` metninde geçse bile eski kaydı sahiplenemez. Kişisel alan silme yerine yayından kaldırma, arşivleme ve geri çekme kullanır. 41 kişisel sayfa testi aktör, grup, sahiplik, özel alanlar, durum geçişleri, eski rota erişimi, yönetim API kısıtı, parola, CSRF ve rolü henüz onaylanmamış hesapların güvenli erişimini doğrular.

---

## 16. Katmanlar ve Dış Servis Sınırı

[README.md](./README.md#mimari-tasarım-katmanlar-layers) katman sorumluluklarını ve mevcut uygulama sınırlarını açıklar. Duyuru, ilan ve başvuru işlemleri `core/services/` servislerinden ORM modellerine ulaşır. Kullanıcı CRUD controller'larında ve bazı kişisel listeleme işlemlerinde doğrudan ORM erişimi bulunur. Ayrı bir repository veya serializer paketi yoktur; API controller'ları model `to_dict()` metotlarıyla JSON yanıtlarını hazırlar. Bellek içi kullanıcı/duyuru modülleri eğitim ve test alternatifleridir.

`core/services/` iş kurallarını ve transaction sınırlarını yönetir. `core/out_services/email_service.py` içindeki `MailtrapSandboxBackend`, Django mailer'ını Mailtrap Sandbox HTTPS API'sine bağlar. Alumni'nin `/api/...` uç noktaları gelen istemci isteklerini karşılar; dış servis adaptörü uygulamadan sağlayıcıya giden çağrıyı yönetir. Gelen API rotaları ve şemaları bu entegrasyonla değişmez.

`MAILTRAP_ENABLED=True` iken `MAILERS['default']` bu adaptörü seçer. Token, sayısal kutu ID'si, zaman aşımı ve gönderen adresi ortam değişkenlerinden alınır. Ayar kapalıyken kayıt ve parola sıfırlama bildirimleri çalışmaz; varsayılan mailer konsol backend'idir. Gerçek token yalnızca Git dışında tutulan `.env` veya sunucu ortamında saklanır.

Hoş geldin bildirimi `transaction.on_commit` ile tetiklenir. Adaptör sabit `sandbox.api.mailtrap.io` adresine tek POST isteği yapar; yönlendirme ve otomatik tekrar deneme yoktur. Gönderim aynı istek içinde senkrondur, varsayılan zaman aşımı 10 saniyedir. Sağlayıcı hataları `MailtrapError` ile özetlenir; kayıt bildirimi bu hatayı yakalayıp hesabı korur, token/alıcı/içerik loglamaz. Kalıcı kuyruk veya garantili teslim bulunmaz. Üyelik onayı/red ve başvurular henüz e-posta göndermez.

`core/test_mailtrap.py`, adaptörü dış ağ kullanmadan ve kayıt bildirimini bellek içi mail backend'iyle doğrular. `python manage.py send_test_email` gerçek Sandbox bağlantısını kontrol eder. Entegrasyon tablo, alan, ilişki veya migration eklemez; ileride kalıcı gönderim kaydı ya da kuyruk tablosu gerekirse şema ve migration'lar ayrıca bu dokümana işlenmelidir.

---

## 17. Parola Sıfırlama ve E-posta Akışı

Kayıt sonrası hoş geldin ve parola sıfırlama mesajları `notification_service` üzerinden metin/HTML şablonları ve aynı Mailtrap Sandbox backend'iyle gönderilir. Kayıt mesajı üyelik onayı veya e-posta doğrulaması sağlamaz. Sıfırlama talebi ise tek başına mevcut parolayı değiştirmez.

| Rota | Davranış |
| --- | --- |
| `/password-reset/` | Anonim GET/POST; giriş ekranındaki Şifremi unuttum bağlantısından açılır. |
| `/password-reset/done/` | Geçerli e-posta biçimindeki her talep için aynı yanıt; hesap varlığı açıklanmaz. |
| `/reset/<uidb64>/<token>/` | Django token doğrulaması; token oturuma alınıp `set-password` adresinde yeni parola formu gösterilir. |
| `/reset/done/` | Yenileme sonrası giriş bağlantısı; otomatik oturum açılmaz. |

`core/services/password_reset_service.py` yalnızca aktif ve kullanılabilir parolası olan hesaplara bağlantı üretir. Normalize adres için 60 saniyelik cache aralığı uygulanır; cache anahtarı e-posta metni yerine anahtarlı hash içerir. Varsayılan bellek içi cache süreç kapsamındadır; çok worker için ortak cache gerekir. Bağlantının kökü istek başlıklarından değil `PUBLIC_SITE_URL` ayarından alınır. Token'lar Django'nun varsayılan üreticisiyle imzalanır; `PASSWORD_RESET_TIMEOUT=3600` ile bir saat geçerlidir ve parola değişince kullanılamaz.

Formlar CSRF, Django parola doğrulayıcıları, şifre tekrarı ve 128 karakter üst sınırı uygular. Bağlantı kullanılırken hesabın aktif ve parolasının kullanılabilir olması yeniden kontrol edilir. Parola değişimi eski giriş oturumlarını geçersizleştirir. Token URL'leri istek loglarında gizlenir; sıfırlama sayfaları `no-store` ve `Referrer-Policy: no-referrer` kullanır.

Sağlayıcı hatası talep ekranında hesap varlığını açıklamaz, teknik hata/token göstermez ve parolayı değiştirmez. Mevcut şema, hesap–profil ilişkisi ve roller korunur; yeni migration veya kalıcı reset tablosu yoktur. `core/test_password_reset.py` talep, e-posta, yenileme, zaman aşımı, tekrar kullanım, CSRF, güvenilir URL, pasif hesap ve eski oturum akışlarını kapsar. REST API sözleşmesi bu Web rotalarından etkilenmez.

---

## 18. Cloudinary ve Profil Fotoğrafı

`0008_profile_avatar` mevcut `core_userprofile` tablosuna yalnızca `avatar_url` ve `avatar_public_id` alanlarını ekler. İkisi de boş metin varsayılanıyla gelir; eski profil ID'leri, hesap bağlantıları ve başvurular korunur. Yerel migration öncesinde SQLite yedeği alınmış, sonrasında mevcut 90 profilin temel alanları ve hesap bağlantılarının aynı kaldığı doğrulanmıştır. Fotoğraf dosyasının baytları veritabanında tutulmaz.

`POST /account/profile/photo/` yükleme veya kaldırma yapar; aktif oturum, bağlı profil ve CSRF gerekir. Kullanıcı başka profil/hesap ID'si ya da kaynak ID göndererek sahipliği değiştiremez. Normal profil formunun alan listesi aynı kalır; avatar alanları bu formdan veya mevcut kullanıcı CRUD API'sinden düzenlenmez. Rehberin mevcut mezun görünürlük kuralları korunur.

`avatar_service` dış yüklemeyi veritabanı kilidi almadan yapar, ardından yalnızca oturum hesabına bağlı profili satır kilidi altında günceller. Yeni kaynak `alumni/avatars/<hesap_id>/<uuid>` biçimindedir. Eski kaynak DB commit'inden sonra silinmeye çalışılır; yeni fotoğraf DB yazımı başarısız olursa temizleme denenir. Ağ işlemi ile DB transaction'ı ortak atomiklik sağlamaz; temizlik hataları hassas içerik olmadan loglanır ve kalıcı yeniden deneme kuyruğu bulunmaz.

`core/out_services/cloudinary_service.py`, sabit Cloudinary HTTPS uç noktasına sunucuda SHA-256 imzası üreterek multipart yükleme ve `destroy` istekleri gönderir. API Secret yerel `.env` veya sunucu ortamında kalır. 5 MB sınırı, JPG/PNG/WebP başlangıç baytları ve sağlayıcının tam görüntü doğrulaması uygulanır. Dosya sunucuda 512×512 içine sığdırılır; URL 160×160 avatar gösterir. SVG, uzak dosya URL'si ve kullanıcı tarafından belirlenen kaynak yolu kabul edilmez. Silme adaptörü yalnızca ilgili hesabın avatar ad alanını kabul eder.

Cloudinary görselleri herkese açık CDN URL'leriyle sunulur; yükleme formu bunu belirtir. Hesap ekranı, profil düzenleme ve mevcut kurallarla görünür mezun kartları fotoğrafı gösterir. `core/test_cloudinary.py` API sözleşmesi, hata yönetimi, boyut/biçim, sahiplik, CSRF ve temizleme davranışını doğrular. Gerçek sağlayıcı testi `python manage.py test_cloudinary` ile geçici PNG yükleyip silerek yapılır. Mevcut REST JSON sözleşmesi değişmez.
