import json
import re
from io import StringIO
from logging import getLogger
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, Client, override_settings
from django.core.management import call_command
from django.db import DataError, IntegrityError, transaction
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from core.models import UserProfile, Announcement, JobPosting, Application
from core.database.factories import UserProfileFactory, AnnouncementFactory
from core.database.seeders import UserProfileSeeder, AnnouncementSeeder, DatabaseSeeder
from core.services import announcement_service, application_service, job_posting_service
from core.services.admin_service import ensure_admin_group
from announcement_model import AnnouncementValidationError, AnnouncementNotFoundError


class AuthenticatedRouteTestCase(TestCase):
    """CRUD ve hata yönetimi testlerini gerçek bir oturumla çalıştırır."""

    def setUp(self):
        super().setUp()
        self.auth_account = get_user_model().objects.create_user(username='route-test-admin', is_staff=True)
        self.auth_account.groups.add(ensure_admin_group())
        self.client.force_login(self.auth_account)


class RequestLoggingTestCase(AuthenticatedRouteTestCase):
    def test_logs_aligned_headers_and_values_per_request(self):
        output = StringIO()
        console_handler = getLogger("core.middleware").handlers[0]

        with patch.object(console_handler, "stream", output):
            health = self.client.get("/api/health/?check=ready")
            created = self.client.post("/api/users/", {
                "name": "Log Testi",
                "birth_date": "2000-01-01",
                "city": "İstanbul",
                "school": "Test Üniversitesi",
            }, content_type="application/json")
            missing = self.client.get("/jobs/jfaşasdş")

        self.assertEqual((health.status_code, created.status_code, missing.status_code), (200, 201, 404))
        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 6)
        for headers, values, request_info in zip(lines[::2], lines[1::2], (
            ["get", "/api/health/", "200"],
            ["post", "/api/users/", "201"],
            ["get", "/jobs/jfa%C5%9Fasd%C5%9F", "404"],
        )):
            self.assertEqual(headers.split(), ["time", "method", "route", "res.type", "duration"])
            timestamp, method, route, status, duration = values.split()
            self.assertRegex(timestamp, r"^\d{2}\.\d{2}\.\d{2}$")
            self.assertEqual([method, route, status], request_info)
            self.assertRegex(duration, r"^\d+ms$")
            self.assertEqual(
                [cell.start() for cell in re.finditer(r"\S+", headers)],
                [cell.start() for cell in re.finditer(r"\S+", values)],
            )


class NotFoundMiddlewareTestCase(AuthenticatedRouteTestCase):
    @override_settings(DEBUG=True)
    def test_unknown_web_route_renders_404_page(self):
        response = self.client.get("/olmayan-sayfa/")

        self.assertContains(response, "Sayfa bulunamadı", status_code=404)
        self.assertTemplateUsed(response, "404.html")

    def test_unknown_api_route_returns_json(self):
        response = self.client.get("/api/olmayan-rota/")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {
            "status": "error",
            "message": "İstenen API adresi bulunamadı.",
        })

    def test_missing_record_keeps_its_api_error(self):
        response = self.client.get("/api/users/999999/")

        self.assertEqual(response.status_code, 404)
        self.assertIn("999999", response.json()["message"])

    def test_missing_web_records_use_generic_page(self):
        for route in (
            "/users/999999/",
            "/announcements/999999/",
            "/jobs/999999/",
            "/applications/999999/",
        ):
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertContains(response, "Ana sayfaya dön", status_code=404)
                self.assertTemplateUsed(response, "404.html")

    def test_missing_web_records_on_write_use_generic_page(self):
        for route, data in (
            ("/jobs/999999/delete/", {"_method": "DELETE"}),
            ("/applications/999999/", {"action": "STATUS", "status": "IN_REVIEW"}),
            ("/applications/999999/delete/", {"action": "DELETE"}),
        ):
            with self.subTest(route=route, data=data):
                response = self.client.post(route, data)
                self.assertEqual(response.status_code, 404)
                self.assertTemplateUsed(response, "404.html")


class ServerErrorGuardianTestCase(AuthenticatedRouteTestCase):
    @override_settings(DEBUG=True)
    def test_unhandled_exception_shows_safe_web_page(self):
        with (
            patch.object(job_posting_service, "get_all_job_postings", side_effect=RuntimeError("internal detail")),
            self.assertLogs("django.request", level="ERROR"),
            self.assertLogs("core.middleware", level="ERROR"),
        ):
            self.client.raise_request_exception = False
            response = self.client.get("/jobs/")

        self.assertContains(response, "500 · Sunucu hatası", status_code=500)
        self.assertNotContains(response, "internal detail", status_code=500)

    def test_api_error_hides_controller_exception_details(self):
        with (
            patch.object(job_posting_service, "get_all_job_postings", side_effect=RuntimeError("internal detail")),
            self.assertLogs("core.middleware", level="ERROR"),
        ):
            response = self.client.get("/api/jobs/")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json(), {
            "status": "error",
            "message": "Sunucu isteği şu anda işleyemiyor.",
        })

    def test_guard_preserves_503_and_retry_after(self):
        unavailable = HttpResponse(
            "internal detail", status=503, reason="internal detail", headers={"Retry-After": "60"}
        )
        with (
            patch("core.controllers.api_job_posting_controller.ApiJobPostingController.list", return_value=unavailable),
            self.assertLogs("core.middleware", level="ERROR") as logs,
        ):
            response = self.client.get("/api/jobs/")

        self.assertNotContains(response, "internal detail", status_code=503)
        self.assertEqual(response.reason_phrase, "Service Unavailable")
        self.assertEqual(response["Retry-After"], "60")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(logs.records[0].getMessage().splitlines()[1].split()[3], "503")


class HomeRouteTestCase(TestCase):
    def test_home_route_renders_main_page(self):
        client = Client()
        response = client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'index.html')
        self.assertContains(response, 'Alumni Portal')

    def test_about_route_renders_about_page(self):
        client = Client()
        response = client.get('/about/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'about.html')
        self.assertContains(response, 'Hakkımızda')



    def test_hello_route_returns_hello_world(self):
        client = Client()
        response = client.get('/hello/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode('utf-8'), 'Hello, World!')

    def test_hello_dynamic_name(self):
        client = Client()
        response = client.get('/hello/Ahmet/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode('utf-8'), 'Hello, Ahmet!')

        response2 = client.get('/hello/Baha/')
        self.assertEqual(response2.status_code, 200)
        self.assertEqual(response2.content.decode('utf-8'), 'Hello, Baha!')

    def test_sum_route(self):
        client = Client()
        response = client.get('/sum/5/10/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode('utf-8'), '15')

        # Test without trailing slash
        response_no_slash = client.get('/sum/12/8')
        self.assertEqual(response_no_slash.status_code, 200)
        self.assertEqual(response_no_slash.content.decode('utf-8'), '20')


class HealthCheckRouteTestCase(TestCase):
    def test_health_check_healt_with_slash(self):
        client = Client()
        response = client.get('/api/healt/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'ok')
        self.assertEqual(data.get('message'), 'healthy')

    def test_health_check_healt_without_slash(self):
        client = Client()
        response = client.get('/api/healt')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'ok')

    def test_health_check_health_with_slash(self):
        client = Client()
        response = client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'ok')

    def test_health_check_post_method_not_allowed(self):
        client = Client()
        response = client.post('/api/healt/')
        self.assertEqual(response.status_code, 405)


class UsersRouteTestCase(AuthenticatedRouteTestCase):
    def test_get_users_page_renders_form_and_cells(self):
        client = self.client
        response = client.get('/users/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users.html')
        self.assertContains(response, 'İsim')
        self.assertContains(response, 'Doğum Tarihi')
        self.assertContains(response, 'Şehir')
        self.assertContains(response, 'Okul')

    def test_get_users_page_without_slash(self):
        client = self.client
        response = client.get('/users')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users.html')

    def test_post_api_users_json_payload(self):
        client = self.client
        payload = {
            'name': 'Ahmet Baha',
            'birth_date': '2001-05-15',
            'city': 'İstanbul',
            'school': 'İstanbul Teknik Üniversitesi'
        }
        response = client.post(
            '/api/users/',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'success')
        self.assertEqual(data['user']['name'], 'Ahmet Baha')
        self.assertEqual(data['user']['city'], 'İstanbul')
        self.assertEqual(data['user']['school'], 'İstanbul Teknik Üniversitesi')

    def test_post_api_users_without_slash(self):
        client = self.client
        payload = {
            'name': 'Baha Badem',
            'birth_date': '2000-04-10',
            'city': 'Ankara',
            'school': 'Hacettepe'
        }
        response = client.post(
            '/api/users',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response['Content-Type'], 'application/json')

    def test_post_api_users_form_data(self):
        client = self.client
        response = client.post('/api/users/', {
            'name': 'Mehmet Öz',
            'birth_date': '1999-10-20',
            'city': 'Ankara',
            'school': 'ODTÜ'
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'success')
        self.assertEqual(data['user']['name'], 'Mehmet Öz')

    def test_get_api_users_lists_all_info(self):
        client = self.client
        # Add 2 users first via POST /api/users/
        client.post('/api/users/', {
            'name': 'Ali Can',
            'birth_date': '1998-02-14',
            'city': 'İzmir',
            'school': 'Ege Üniversitesi'
        })
        client.post('/api/users/', {
            'name': 'Ayşe Demir',
            'birth_date': '2002-07-21',
            'city': 'Bursa',
            'school': 'Uludağ Üniversitesi'
        })

        # Now GET /api/users/
        response = client.get('/api/users/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'success')
        self.assertEqual(data.get('count'), 2)
        users = data.get('users', [])
        self.assertEqual(len(users), 2)
        # Check all fields exist in list items
        first = users[0]
        self.assertIn('id', first)
        self.assertIn('name', first)
        self.assertIn('birth_date', first)
        self.assertIn('city', first)
        self.assertIn('school', first)

    def test_get_api_users_without_slash(self):
        client = self.client
        response = client.get('/api/users')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')

    def test_post_api_users_missing_fields_error(self):
        client = self.client
        response = client.post('/api/users/', {
            'name': 'Eksik Kullanıcı'
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'error')

    def test_post_api_users_invalid_date_error(self):
        client = self.client
        response = client.post('/api/users/', {
            'name': 'Test',
            'birth_date': 'invalid-date',
            'city': 'Ankara',
            'school': 'ODTÜ'
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'error')

    def test_put_api_users_full_update(self):
        client = self.client
        # Create a user first
        create_res = client.post(
            '/api/users/',
            data=json.dumps({
                'name': 'Eski İsim',
                'birth_date': '2000-01-01',
                'city': 'Eski Şehir',
                'school': 'Eski Okul'
            }),
            content_type='application/json'
        )
        user_id = create_res.json()['user']['id']

        # Update via PUT /api/users/<user_id>/
        put_payload = {
            'name': 'Yeni İsim',
            'birth_date': '1995-12-12',
            'city': 'Yeni Şehir',
            'school': 'Yeni Okul'
        }
        response = client.put(
            f'/api/users/{user_id}/',
            data=json.dumps(put_payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'success')
        self.assertEqual(data['user']['name'], 'Yeni İsim')
        self.assertEqual(data['user']['birth_date'], '1995-12-12')
        self.assertEqual(data['user']['city'], 'Yeni Şehir')
        self.assertEqual(data['user']['school'], 'Yeni Okul')

    def test_put_api_users_missing_field_error(self):
        client = self.client
        create_res = client.post(
            '/api/users/',
            data=json.dumps({
                'name': 'Test İsim',
                'birth_date': '2000-01-01',
                'city': 'Ankara',
                'school': 'ODTÜ'
            }),
            content_type='application/json'
        )
        user_id = create_res.json()['user']['id']

        # Missing 'school' and 'city' in PUT
        response = client.put(
            f'/api/users/{user_id}/',
            data=json.dumps({'name': 'Sadece İsim'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data.get('status'), 'error')

    def test_patch_api_users_partial_update_city(self):
        client = self.client
        create_res = client.post(
            '/api/users/',
            data=json.dumps({
                'name': 'Baha Badem',
                'birth_date': '2001-04-12',
                'city': 'Ankara',
                'school': 'Hacettepe Üniversitesi'
            }),
            content_type='application/json'
        )
        user_id = create_res.json()['user']['id']

        # PATCH: Only change city
        response = client.patch(
            f'/api/users/{user_id}/',
            data=json.dumps({'city': 'İstanbul'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get('status'), 'success')
        self.assertEqual(data['user']['city'], 'İstanbul')
        # Check name and school remained unchanged
        self.assertEqual(data['user']['name'], 'Baha Badem')
        self.assertEqual(data['user']['school'], 'Hacettepe Üniversitesi')

    def test_patch_api_users_partial_update_school_via_body_id(self):
        client = self.client
        create_res = client.post(
            '/api/users/',
            data=json.dumps({
                'name': 'Can Yılmaz',
                'birth_date': '1999-03-15',
                'city': 'İzmir',
                'school': 'Ege Üniversitesi'
            }),
            content_type='application/json'
        )
        user_id = create_res.json()['user']['id']

        # PATCH to /api/users/ with ID inside payload
        response = client.patch(
            '/api/users/',
            data=json.dumps({'id': user_id, 'school': 'Dokuz Eylül Üniversitesi'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['user']['school'], 'Dokuz Eylül Üniversitesi')
        self.assertEqual(data['user']['city'], 'İzmir')

    def test_put_patch_not_found(self):
        client = self.client
        response = client.patch(
            '/api/users/99999/',
            data=json.dumps({'city': 'Bursa'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 404)

    def test_delete_api_user_by_url(self):
        client = self.client
        create_res = client.post(
            '/api/users/',
            data=json.dumps({
                'name': 'Silinecek Kullanıcı',
                'birth_date': '2000-01-01',
                'city': 'Konya',
                'school': 'Selçuk Üniversitesi'
            }),
            content_type='application/json'
        )
        user_id = create_res.json()['user']['id']

        # Delete user via DELETE /api/users/<user_id>/
        response = client.delete(f'/api/users/{user_id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('status'), 'success')
        self.assertEqual(data.get('deleted_id'), user_id)

        # Confirm user no longer exists
        get_res = client.get(f'/api/users/{user_id}/')
        self.assertEqual(get_res.status_code, 404)

    def test_delete_api_user_by_body_id(self):
        client = self.client
        create_res = client.post(
            '/api/users/',
            data=json.dumps({
                'name': 'Gövdeden Silinecek',
                'birth_date': '1997-06-10',
                'city': 'Antalya',
                'school': 'Akdeniz Üniversitesi'
            }),
            content_type='application/json'
        )
        user_id = create_res.json()['user']['id']

        response = client.delete(
            '/api/users/',
            data=json.dumps({'id': user_id}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get('status'), 'success')

    def test_delete_not_found(self):
        client = self.client
        response = client.delete('/api/users/99999/')
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data.get('status'), 'error')

    def test_delete_missing_id_error(self):
        client = self.client
        response = client.delete('/api/users/')
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data.get('status'), 'error')

    def test_api_users_invalid_method(self):
        client = self.client
        response = client.trace('/api/users/')
        self.assertEqual(response.status_code, 405)


class SwaggerRouteTestCase(TestCase):
    def test_swagger_ui_with_slash(self):
        client = Client()
        response = client.get('/api/swagger/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'swagger.html')
        self.assertContains(response, 'Swagger API Docs')

    def test_swagger_ui_without_slash(self):
        client = Client()
        response = client.get('/api/swagger')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'swagger.html')

    def test_swagger_json_endpoint(self):
        client = Client()
        response = client.get('/api/swagger.json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = response.json()
        self.assertEqual(data.get('openapi'), '3.0.0')
        self.assertIn('/api/healt/', data.get('paths', {}))
        self.assertIn('/api/users/', data.get('paths', {}))
        self.assertIn('Health', [t['name'] for t in data.get('tags', [])])
        self.assertIn('Users', [t['name'] for t in data.get('tags', [])])


class AnnouncementModelTestCase(TestCase):
    """core/models.py içerisindeki Announcement ORM modeli birim testleri."""

    def test_announcement_creation_and_defaults(self):
        ann = Announcement.objects.create(
            title="Kariyer Fuarı 2026",
            content="Tüm mezun ve öğrencilerimiz davetlidir.",
        )
        self.assertIsNotNone(ann.id)
        self.assertEqual(ann.author, "Mezunlar Koordinatörlüğü")
        self.assertEqual(ann.category, "Genel")
        self.assertTrue(ann.is_active)
        self.assertIn("Kariyer Fuarı 2026", str(ann))

    def test_announcement_to_dict_bilingual(self):
        ann = Announcement.objects.create(
            title="Mezun Buluşması",
            content="Geleneksel mezun buluşması kampüste yapılacaktır.",
            author="Rektörlük",
            category="Etkinlik",
            is_active=True,
        )
        data = ann.to_dict()
        # İngilizce alanlar
        self.assertEqual(data["id"], ann.id)
        self.assertEqual(data["title"], "Mezun Buluşması")
        self.assertEqual(data["content"], "Geleneksel mezun buluşması kampüste yapılacaktır.")
        self.assertEqual(data["author"], "Rektörlük")
        self.assertEqual(data["category"], "Etkinlik")
        self.assertTrue(data["is_active"])
        # Türkçe alias alanlar
        self.assertEqual(data["baslik"], "Mezun Buluşması")
        self.assertEqual(data["icerik"], "Geleneksel mezun buluşması kampüste yapılacaktır.")
        self.assertEqual(data["yazar"], "Rektörlük")
        self.assertEqual(data["kategori"], "Etkinlik")
        self.assertTrue(data["aktif_mi"])


class DatabaseFactoryAndSeederTestCase(TestCase):
    """Database Factory ve Seeder mimarisinin kapsamlı birim ve entegrasyon testleri."""

    def test_user_profile_factory_build_and_create(self):
        factory = UserProfileFactory()
        
        # build: Sadece hafızada, DB ID'si olmamalı
        built_user = factory.build(city="İzmir")
        self.assertIsNone(built_user.id)
        self.assertEqual(built_user.city, "İzmir")
        self.assertTrue(len(built_user.name) >= 3)

        # create: Veritabanına yazılmalı, ID atanmalı
        created_user = factory.create(city="Bursa")
        self.assertIsNotNone(created_user.id)
        self.assertEqual(created_user.city, "Bursa")
        self.assertTrue(UserProfile.objects.filter(id=created_user.id).exists())

    def test_announcement_factory_build_and_create(self):
        factory = AnnouncementFactory()

        # build
        built_ann = factory.build(category="Kariyer")
        self.assertIsNone(built_ann.id)
        self.assertEqual(built_ann.category, "Kariyer")
        self.assertTrue(built_ann.is_active)

        # create
        created_ann = factory.create(category="Etkinlik")
        self.assertIsNotNone(created_ann.id)
        self.assertEqual(created_ann.category, "Etkinlik")
        self.assertTrue(Announcement.objects.filter(id=created_ann.id).exists())

    def test_factory_batch_operations(self):
        user_factory = UserProfileFactory()
        ann_factory = AnnouncementFactory()

        # build_batch
        built_users = user_factory.build_batch(3)
        self.assertEqual(len(built_users), 3)
        for u in built_users:
            self.assertIsNone(u.id)

        # create_batch
        created_anns = ann_factory.create_batch(4)
        self.assertEqual(len(created_anns), 4)
        for a in created_anns:
            self.assertIsNotNone(a.id)

    def test_user_seeder_idempotency(self):
        seeder = UserProfileSeeder()

        # 1. Çalıştırma (Çekirdek kullanıcılar eklenir)
        report1 = seeder.seed(count=0)
        self.assertEqual(report1["created"], len(UserProfileSeeder.CORE_USERS))
        self.assertEqual(report1["existing"], 0)

        # 2. Çalıştırma (Çekirdek kullanıcılar mükerrer eklenmemeli)
        report2 = seeder.seed(count=0)
        self.assertEqual(report2["created"], 0)
        self.assertEqual(report2["existing"], len(UserProfileSeeder.CORE_USERS))

    def test_announcement_seeder_idempotency(self):
        seeder = AnnouncementSeeder()

        # 1. Çalıştırma
        report1 = seeder.seed(count=0)
        self.assertTrue(report1["created"] > 0)
        self.assertEqual(report1["existing"], 0)

        # 2. Çalıştırma
        report2 = seeder.seed(count=0)
        self.assertEqual(report2["created"], 0)
        self.assertEqual(report2["existing"], report1["created"])

    def test_master_database_seeder_and_clear(self):
        master = DatabaseSeeder()
        report = master.seed(users_count=3, announcements_count=2)
        self.assertEqual(report["status"], "success")
        self.assertTrue(report["users"]["total"] >= 3)
        self.assertTrue(report["announcements"]["total"] >= 2)

        # Temizleme testi
        deleted = master.clear()
        self.assertTrue(deleted > 0)
        self.assertEqual(UserProfile.objects.count(), 0)
        self.assertEqual(Announcement.objects.count(), 0)

    def test_seed_management_command(self):
        out = StringIO()
        call_command(
            "seed",
            users=2,
            announcements=2,
            no_input=True,
            stdout=out
        )
        output = out.getvalue()
        self.assertIn("VERİTABANI TOHUMLAMA", output)
        self.assertIn("BAŞARIYLA TAMAMLANDI", output)


class AnnouncementDatabaseCrudTestCase(AuthenticatedRouteTestCase):
    """
    Announcement CRUD operasyonlarının doğrudan veritabanı (Django ORM / SQLite)
    üzerinde çalıştığını doğrulayan kapsamlı entegrasyon testleri.
    """

    def setUp(self):
        super().setUp()

    def test_announcement_db_service_crud(self):
        # 1. CREATE via DB service
        ann = announcement_service.create_announcement(
            title="DB Test Duyurusu",
            content="Veritabanına doğrudan yazılan duyuru içeriği...",
            author="Bilgi İşlem",
            category="Genel",
            is_active=True
        )
        self.assertIsNotNone(ann.id)
        self.assertTrue(Announcement.objects.filter(id=ann.id).exists())

        # 2. READ via DB service
        fetched = announcement_service.get_announcement(ann.id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.title, "DB Test Duyurusu")

        # 3. UPDATE / PATCH via DB service
        patched = announcement_service.patch_announcement(ann.id, title="Güncellenmiş DB Duyurusu")
        self.assertEqual(patched.title, "Güncellenmiş DB Duyurusu")
        
        # Veritabanında güncellendiğini teyit et
        db_record = Announcement.objects.get(id=ann.id)
        self.assertEqual(db_record.title, "Güncellenmiş DB Duyurusu")

        # 4. DELETE via DB service
        announcement_service.delete_announcement(ann.id)
        self.assertFalse(Announcement.objects.filter(id=ann.id).exists())

    def test_web_announcement_crud_via_db(self):
        # 1. CREATE via Web Form (POST)
        res_post = self.client.post("/announcements/create/", data={
            "title": "Web DB Entegrasyon Duyurusu",
            "content": "Web arayüzünden veritabanına eklenen duyuru metni.",
            "author": "Rektörlük",
            "category": "Etkinlik",
            "is_active": "true"
        })
        self.assertEqual(res_post.status_code, 201)
        
        # Veritabanında kaydın oluştuğunu teyit et
        created_ann = Announcement.objects.filter(title="Web DB Entegrasyon Duyurusu").first()
        self.assertIsNotNone(created_ann)
        self.assertEqual(created_ann.category, "Etkinlik")

        # 2. READ via Web List (GET)
        res_get = self.client.get("/announcements/")
        self.assertEqual(res_get.status_code, 200)
        self.assertContains(res_get, "Web DB Entegrasyon Duyurusu")

        # 3. DELETE via Web (POST _method=DELETE)
        res_del = self.client.post(f"/announcements/{created_ann.id}/delete/", data={"_method": "DELETE"})
        self.assertEqual(res_del.status_code, 200)
        self.assertFalse(Announcement.objects.filter(id=created_ann.id).exists())

    def test_api_announcement_crud_via_db(self):
        # 1. CREATE via REST API (POST)
        payload = {
            "title": "REST API DB Duyurusu",
            "content": "REST API ile veritabanına kaydedilen duyuru.",
            "author": "Kariyer Merkezi",
            "category": "Kariyer",
            "is_active": True
        }
        res_post = self.client.post(
            "/api/announcements/",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res_post.status_code, 201)
        post_data = res_post.json()
        self.assertEqual(post_data.get("status"), "success")
        ann_id = post_data["announcement"]["id"]

        # Veritabanında kontrol
        self.assertTrue(Announcement.objects.filter(id=ann_id).exists())

        # 2. DETAIL via REST API (GET)
        res_detail = self.client.get(f"/api/announcements/{ann_id}/")
        self.assertEqual(res_detail.status_code, 200)
        self.assertEqual(res_detail.json()["announcement"]["title"], "REST API DB Duyurusu")

        # 3. PATCH via REST API (PATCH)
        res_patch = self.client.patch(
            f"/api/announcements/{ann_id}/",
            data=json.dumps({"title": "API ile Başlık Değişti"}),
            content_type="application/json"
        )
        self.assertEqual(res_patch.status_code, 200)
        
        # Veritabanında güncellendiğini doğrula
        refreshed = Announcement.objects.get(id=ann_id)
        self.assertEqual(refreshed.title, "API ile Başlık Değişti")

        # 4. DELETE via REST API (DELETE)
        res_del = self.client.delete(f"/api/announcements/{ann_id}/")
        self.assertEqual(res_del.status_code, 200)
        self.assertFalse(Announcement.objects.filter(id=ann_id).exists())


class JobPostingModelTestCase(TestCase):
    def setUp(self):
        import datetime
        self.user = UserProfile.objects.create(
            name="Ali Veli",
            birth_date=datetime.date(1995, 6, 15),
            city="İstanbul",
            school="İTÜ"
        )

    def test_job_posting_creation_and_attributes(self):
        import datetime
        job = JobPosting.objects.create(
            poster=self.user,
            title="Kıdemli Python Geliştirici",
            company_name="Teknoloji A.Ş.",
            description="Django ve DDD mimarisi deneyimli mühendis aranıyor.",
            employment_type="FULL_TIME",
            location="İstanbul / Hibrit",
            salary_range="100.000 - 150.000 TL",
            contact_email="ik@teknoloji.com",
            application_url="https://teknoloji.com/kariyer",
            is_active=True,
            deadline=datetime.date.today() + datetime.timedelta(days=30)
        )
        self.assertEqual(str(job), "Kıdemli Python Geliştirici @ Teknoloji A.Ş. (Tam Zamanlı)")
        self.assertFalse(job.is_expired)
        self.assertEqual(job.poster, self.user)

    def test_job_posting_expired(self):
        import datetime
        job = JobPosting.objects.create(
            title="Stajyer",
            company_name="Test Co",
            description="Staj ilanı detayı.",
            employment_type="INTERNSHIP",
            location="Ankara",
            contact_email="test@test.com",
            deadline=datetime.date.today() - datetime.timedelta(days=1)
        )
        self.assertTrue(job.is_expired)

    def test_database_rejects_title_longer_than_120_characters(self):
        with self.assertRaises((DataError, IntegrityError)), transaction.atomic():
            JobPosting.objects.create(
                title="Ş" * 121,
                company_name="Test Co",
                contact_email="test@example.com",
            )

    def test_job_posting_to_dict(self):
        job = JobPosting.objects.create(
            poster=self.user,
            title="Yazılım Mühendisi",
            company_name="Acme",
            description="İş açıklaması.",
            employment_type="FULL_TIME",
            location="Remote",
            contact_email="acme@test.com"
        )
        data = job.to_dict()
        self.assertEqual(data["title"], "Yazılım Mühendisi")
        self.assertEqual(data["baslik"], "Yazılım Mühendisi")
        self.assertEqual(data["company_name"], "Acme")
        self.assertEqual(data["sirket"], "Acme")
        self.assertEqual(data["poster_id"], self.user.id)
        self.assertEqual(data["ilan_sahibi_id"], self.user.id)
        self.assertTrue(data["is_active"])
        self.assertFalse(data["is_expired"])


class JobPostingRoutesTestCase(AuthenticatedRouteTestCase):
    """
    Doğrudan (Direct) ve İç İçe (Nested) rotaların Web ve REST API entegrasyon testleri.
    """
    def setUp(self):
        super().setUp()
        import datetime
        self.user = UserProfile.objects.create(
            name="Zeynep Kaya",
            birth_date=datetime.date(1998, 4, 20),
            city="İzmir",
            school="Ege Üniversitesi"
        )
        self.other_user = UserProfile.objects.create(
            name="Mehmet Öz",
            birth_date=datetime.date(1996, 8, 10),
            city="Ankara",
            school="ODTÜ"
        )
        self.job1 = JobPosting.objects.create(
            poster=self.user,
            title="Frontend Geliştirici",
            company_name="WebCorp",
            description="Vue/React bilen arayüz geliştirici aranıyor.",
            employment_type="FULL_TIME",
            location="İzmir",
            contact_email="kariyer@webcorp.com"
        )
        self.job2 = JobPosting.objects.create(
            poster=self.other_user,
            title="Veri Bilimci",
            company_name="DataLab",
            description="Python ve makine öğrenimi uzmanı.",
            employment_type="HYBRID",
            location="Ankara",
            contact_email="ik@datalab.com"
        )

    # --------------------------------------------------------------------------
    # 1. DIRECT ROUTES TESTS (Web & API)
    # --------------------------------------------------------------------------
    def test_direct_web_list(self):
        """Doğrudan Web rota: GET /jobs/"""
        res = self.client.get('/jobs/')
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'job_postings.html')
        self.assertContains(res, 'Frontend Geliştirici')
        self.assertContains(res, 'Veri Bilimci')

    def test_direct_web_create(self):
        """Web formundan yayınlanan ilan varsayılan olarak başvuru kabul eder."""
        res = self.client.post('/jobs/create/', {
            'title': 'DevOps Mühendisi',
            'company_name': 'CloudNet',
            'employment_type': 'REMOTE',
            'contact_email': 'devops@cloudnet.com'
        })
        self.assertEqual(res.status_code, 200)
        job = JobPosting.objects.get(title='DevOps Mühendisi')
        self.assertTrue(job.is_active)
        self.assertEqual(job.location, "")
        self.assertEqual(job.description, "")

        res = self.client.post(f'/jobs/{job.id}/applications/create/', {
            'applicant_id': self.user.id
        })
        self.assertEqual(res.status_code, 200)
        self.assertTrue(Application.objects.filter(job=job, applicant=self.user).exists())

    def test_job_write_required_fields_and_title_length(self):
        create_url = "/api/jobs/"
        payload = {"title": "Ş" * 120, "company": "Test Co", "contact_email": "test@example.com"}
        response = self.client.post(create_url, payload, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        saved = response.json()["job_posting"]
        self.assertEqual(saved["title"], payload["title"])
        self.assertEqual(saved["location"], "")
        self.assertEqual(saved["description"], "")

        detail_url = f"/api/jobs/{saved['id']}/"
        for write, url in ((self.client.post, create_url), (self.client.put, detail_url)):
            for field in ("title", "company"):
                with self.subTest(method=write.__name__, missing=field):
                    invalid = {key: value for key, value in payload.items() if key != field}
                    self.assertEqual(write(url, invalid, content_type="application/json").status_code, 400)
            too_long = {**payload, "title": "Ş" * 121}
            self.assertEqual(write(url, too_long, content_type="application/json").status_code, 400)

        for invalid in ({"title": "Ş" * 121}, {"title": None}, {"company_name": "   "}):
            with self.subTest(patch=invalid):
                response = self.client.patch(detail_url, invalid, content_type="application/json")
                self.assertEqual(response.status_code, 400)
        self.assertEqual(JobPosting.objects.get(pk=saved["id"]).title, payload["title"])

    def test_put_and_patch_optional_job_fields(self):
        url = f"/api/users/{self.user.id}/jobs/{self.job1.id}/"
        response = self.client.patch(url, {"city": "Ankara"}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job_posting"]["location"], "Ankara")
        self.assertEqual(response.json()["job_posting"]["description"], self.job1.description)

        response = self.client.patch(url, {"description": None}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job_posting"]["description"], "")
        self.assertEqual(response.json()["job_posting"]["location"], "Ankara")

        response = self.client.put(url, {
            "title": self.job1.title,
            "company_name": self.job1.company_name,
            "contact_email": self.job1.contact_email,
        }, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job_posting"]["location"], "")
        self.assertEqual(response.json()["job_posting"]["description"], "")

    def test_direct_api_crud(self):
        """Doğrudan REST API rotaları: /api/jobs/"""
        # GET
        res_get = self.client.get('/api/jobs/')
        self.assertEqual(res_get.status_code, 200)
        data = res_get.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["count"], 2)

        # POST
        payload = {
            "title": "Mobil Geliştirici",
            "company_name": "AppWorks",
            "description": "Flutter ve iOS/Android bilgisi.",
            "employment_type": "FULL_TIME",
            "location": "İstanbul",
            "contact_email": "hr@appworks.com"
        }
        res_post = self.client.post(
            '/api/jobs/',
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res_post.status_code, 201)
        created_id = res_post.json()["job_posting"]["id"]

        # GET SINGLE
        res_detail = self.client.get(f'/api/jobs/{created_id}/')
        self.assertEqual(res_detail.status_code, 200)
        self.assertEqual(res_detail.json()["job_posting"]["title"], "Mobil Geliştirici")

        # PATCH
        res_patch = self.client.patch(
            f'/api/jobs/{created_id}/',
            data=json.dumps({"title": "Kıdemli Mobil Geliştirici"}),
            content_type="application/json"
        )
        self.assertEqual(res_patch.status_code, 200)
        self.assertEqual(res_patch.json()["job_posting"]["title"], "Kıdemli Mobil Geliştirici")

        # DELETE
        res_del = self.client.delete(f'/api/jobs/{created_id}/')
        self.assertEqual(res_del.status_code, 200)
        self.assertFalse(JobPosting.objects.filter(id=created_id).exists())

    # --------------------------------------------------------------------------
    # 2. NESTED ROUTES TESTS (Web & API)
    # --------------------------------------------------------------------------
    def test_nested_web_list(self):
        """İç İçe Web rota: GET /users/<user_id>/jobs/"""
        res = self.client.get(f'/users/{self.user.id}/jobs/')
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'job_postings.html')
        self.assertContains(res, 'Frontend Geliştirici')
        self.assertNotContains(res, 'Veri Bilimci')  # Mehmet Öz'ün ilanı görünmemeli

    def test_nested_api_list(self):
        """İç İçe REST API: GET /api/users/<user_id>/jobs/"""
        res = self.client.get(f'/api/users/{self.user.id}/jobs/')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertTrue(data.get("nested"))
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["job_postings"][0]["title"], "Frontend Geliştirici")

    def test_nested_api_create(self):
        """İç İçe REST API: POST /api/users/<user_id>/jobs/"""
        payload = {
            "title": "Backend Go Geliştirici",
            "company_name": "GoLab",
            "description": "Mikroservis mimarisinde deneyimli.",
            "employment_type": "FULL_TIME",
            "location": "İzmir",
            "contact_email": "ik@golab.com"
        }
        res = self.client.post(
            f'/api/users/{self.user.id}/jobs/',
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        new_job_data = res.json()["job_posting"]
        self.assertEqual(new_job_data["poster_id"], self.user.id)
        self.assertEqual(new_job_data["ilan_sahibi_id"], self.user.id)

    def test_nested_api_single_detail(self):
        """İç İçe REST API: GET /api/users/<user_id>/jobs/<job_id>/"""
        # Kullanıcının kendi ilanı -> 200 OK
        res = self.client.get(f'/api/users/{self.user.id}/jobs/{self.job1.id}/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["job_posting"]["id"], self.job1.id)

        # Başka bir kullanıcının ilanı -> 404 (İlişki eşleşmiyor)
        res_wrong = self.client.get(f'/api/users/{self.user.id}/jobs/{self.job2.id}/')
        self.assertEqual(res_wrong.status_code, 404)

        # Olmayan kullanıcı -> 404
        res_no_user = self.client.get(f'/api/users/999999/jobs/{self.job1.id}/')
        self.assertEqual(res_no_user.status_code, 404)

    def test_nested_api_delete(self):
        """İç İçe REST API: DELETE /api/users/<user_id>/jobs/<job_id>/"""
        res = self.client.delete(f'/api/users/{self.user.id}/jobs/{self.job1.id}/')
        self.assertEqual(res.status_code, 200)
        self.assertFalse(JobPosting.objects.filter(id=self.job1.id).exists())


class ApplicationModelTestCase(TestCase):
    """
    Application Domain Modeli & Servis Katmanı Doğrulama Testleri.
    """
    def setUp(self):
        import datetime
        from django.db import IntegrityError
        self.IntegrityError = IntegrityError
        self.user = UserProfile.objects.create(
            name="Ali Yılmaz",
            birth_date=datetime.date(1995, 3, 15),
            city="İstanbul",
            school="Boğaziçi Üniversitesi"
        )
        self.applicant = UserProfile.objects.create(
            name="Ayşe Demir",
            birth_date=datetime.date(1999, 7, 22),
            city="Ankara",
            school="ODTÜ"
        )
        self.job = JobPosting.objects.create(
            poster=self.user,
            title="Full Stack Developer",
            company_name="TeknoA.Ş.",
            description="Django ve React bilen geliştirici.",
            employment_type="FULL_TIME",
            location="İstanbul",
            contact_email="ik@tekno.com"
        )

    def test_create_application(self):
        """Başvuru nesnesi başarıyla oluşturulabilmeli."""
        app = Application.objects.create(
            job=self.job,
            applicant=self.applicant,
            cover_letter="Merhaba, ilanınızla ilgileniyorum.",
            resume_url="https://linkedin.com/in/aysedemir",
            status="PENDING"
        )
        self.assertIsNotNone(app.id)
        self.assertEqual(app.job, self.job)
        self.assertEqual(app.applicant, self.applicant)
        self.assertEqual(app.status, "PENDING")

    def test_str_representation(self):
        """__str__ metodunun çıktısı kontrol edilmeli."""
        app = Application.objects.create(
            job=self.job,
            applicant=self.applicant,
            cover_letter="Ön yazı metni.",
            status="IN_REVIEW"
        )
        expected = f"{self.applicant.name} -> {self.job.title} (İncelemede)"
        self.assertEqual(str(app), expected)

    def test_to_dict_bilingual(self):
        """to_dict() metodu hem Türkçe hem İngilizce alias anahtarları dönmeli."""
        app = Application.objects.create(
            job=self.job,
            applicant=self.applicant,
            cover_letter="Bilingual test",
            resume_url="https://cv.link/123",
            status="ACCEPTED"
        )
        d = app.to_dict()
        # EN keys
        self.assertEqual(d["job_id"], self.job.id)
        self.assertEqual(d["applicant_id"], self.applicant.id)
        self.assertEqual(d["applicant_name"], "Ayşe Demir")
        self.assertEqual(d["job_title"], "Full Stack Developer")
        self.assertEqual(d["cover_letter"], "Bilingual test")
        self.assertEqual(d["resume_url"], "https://cv.link/123")
        self.assertEqual(d["status"], "ACCEPTED")

        # TR alias keys
        self.assertEqual(d["ilan_id"], self.job.id)
        self.assertEqual(d["basvuran_id"], self.applicant.id)
        self.assertEqual(d["basvuran_adi"], "Ayşe Demir")
        self.assertEqual(d["ilan_basligi"], "Full Stack Developer")
        self.assertEqual(d["on_yazi"], "Bilingual test")
        self.assertEqual(d["cv_linki"], "https://cv.link/123")
        self.assertEqual(d["durum"], "ACCEPTED")

    def test_unique_together_constraint(self):
        """Aynı kullanıcı aynı ilana ikinci kez başvuramaz (unique_together)."""
        Application.objects.create(
            job=self.job,
            applicant=self.applicant,
            cover_letter="İlk başvuru"
        )
        with self.assertRaises(self.IntegrityError):
            Application.objects.create(
                job=self.job,
                applicant=self.applicant,
                cover_letter="İkinci başvuru (yinelenen)"
            )

    def test_cascade_delete_job(self):
        """İlan silindiğinde başvuru da silinmeli (CASCADE)."""
        app = Application.objects.create(
            job=self.job,
            applicant=self.applicant
        )
        app_id = app.id
        self.job.delete()
        self.assertFalse(Application.objects.filter(id=app_id).exists())

    def test_cascade_delete_applicant(self):
        """Başvuran silindiğinde başvuru da silinmeli (CASCADE)."""
        app = Application.objects.create(
            job=self.job,
            applicant=self.applicant
        )
        app_id = app.id
        self.applicant.delete()
        self.assertFalse(Application.objects.filter(id=app_id).exists())


class ApplicationRoutesTestCase(AuthenticatedRouteTestCase):
    """
    Application Doğrudan (Direct) ve İç İçe (Nested: Job & User) Rotalar Entegrasyon Testleri.
    """
    def setUp(self):
        super().setUp()
        import datetime
        self.employer = UserProfile.objects.create(
            name="Ahmet Şirketçi",
            birth_date=datetime.date(1990, 1, 1),
            city="İstanbul",
            school="İTÜ"
        )
        self.candidate1 = UserProfile.objects.create(
            name="Zehra Başvuran",
            birth_date=datetime.date(1997, 5, 10),
            city="Ankara",
            school="ODTÜ"
        )
        self.candidate2 = UserProfile.objects.create(
            name="Can Başvuran",
            birth_date=datetime.date(1998, 9, 15),
            city="İzmir",
            school="Ege Üniversitesi"
        )
        self.job1 = JobPosting.objects.create(
            poster=self.employer,
            title="Backend Mühendisi",
            company_name="CloudNet",
            description="Python & Django",
            employment_type="FULL_TIME",
            location="İstanbul",
            contact_email="ik@cloudnet.com"
        )
        self.job2 = JobPosting.objects.create(
            poster=self.employer,
            title="Frontend Uzmanı",
            company_name="CloudNet",
            description="React & Next.js",
            employment_type="REMOTE",
            location="Remote",
            contact_email="ik@cloudnet.com"
        )
        self.app1 = Application.objects.create(
            job=self.job1,
            applicant=self.candidate1,
            cover_letter="Backend pozisyonuna başvuruyorum.",
            resume_url="https://linkedin.com/in/zehra",
            status="PENDING"
        )

    # --------------------------------------------------------------------------
    # 1. DIRECT ROUTES (Web & REST API)
    # --------------------------------------------------------------------------
    def test_direct_web_list(self):
        """GET /applications/ -> Web listesi render edilmeli."""
        res = self.client.get('/applications/')
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'applications.html')
        self.assertContains(res, 'Backend Mühendisi')
        self.assertContains(res, 'Zehra Başvuran')

    def test_direct_web_create(self):
        """POST /applications/create/ -> Yeni başvuru eklenmeli."""
        res = self.client.post('/applications/create/', {
            'job_id': self.job2.id,
            'applicant_id': self.candidate2.id,
            'cover_letter': 'Frontend rolü için uygunum.',
            'resume_url': 'https://portfolio.can.dev',
            'status': 'PENDING'
        })
        self.assertEqual(res.status_code, 200)
        self.assertTrue(Application.objects.filter(job=self.job2, applicant=self.candidate2).exists())

    def test_direct_web_detail(self):
        """GET /applications/<id>/ -> Detay sayfası render edilmeli."""
        res = self.client.get(f'/applications/{self.app1.id}/')
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'applications.html')

    def test_direct_web_status_update(self):
        """POST /applications/<id>/ with action=STATUS -> Durum güncellenmeli."""
        res = self.client.post(f'/applications/{self.app1.id}/', {
            'action': 'STATUS',
            'status': 'IN_REVIEW'
        })
        self.assertEqual(res.status_code, 200)
        self.app1.refresh_from_db()
        self.assertEqual(self.app1.status, 'IN_REVIEW')

    def test_direct_web_delete(self):
        """POST /applications/<id>/ with action=DELETE -> Başvuru silinmeli."""
        res = self.client.post(f'/applications/{self.app1.id}/', {
            'action': 'DELETE'
        })
        self.assertEqual(res.status_code, 200)
        self.assertFalse(Application.objects.filter(id=self.app1.id).exists())

    def test_direct_api_crud(self):
        """Doğrudan REST API: /api/applications/ (GET, POST, GET single, PUT, PATCH, DELETE)"""
        # GET ALL
        res_get = self.client.get('/api/applications/')
        self.assertEqual(res_get.status_code, 200)
        data = res_get.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["count"], 1)

        # POST
        payload = {
            "job_id": self.job1.id,
            "applicant_id": self.candidate2.id,
            "cover_letter": "REST API üzerinden başvuru yapıyorum.",
            "resume_url": "https://linkedin.com/in/can",
            "status": "PENDING"
        }
        res_post = self.client.post(
            '/api/applications/',
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res_post.status_code, 201)
        created_id = res_post.json()["application"]["id"]

        # POST DUPLICATE -> 409 Conflict
        res_dup = self.client.post(
            '/api/applications/',
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res_dup.status_code, 409)

        # GET SINGLE
        res_single = self.client.get(f'/api/applications/{created_id}/')
        self.assertEqual(res_single.status_code, 200)
        self.assertEqual(res_single.json()["application"]["id"], created_id)

        # PUT
        res_put = self.client.put(
            f'/api/applications/{created_id}/',
            data=json.dumps({
                "job_id": self.job1.id,
                "applicant_id": self.candidate2.id,
                "cover_letter": "Tamamen yenilenmiş ön yazı.",
                "status": "IN_REVIEW"
            }),
            content_type="application/json"
        )
        self.assertEqual(res_put.status_code, 200)
        self.assertEqual(res_put.json()["application"]["status"], "IN_REVIEW")

        # PATCH
        res_patch = self.client.patch(
            f'/api/applications/{created_id}/',
            data=json.dumps({"status": "ACCEPTED"}),
            content_type="application/json"
        )
        self.assertEqual(res_patch.status_code, 200)
        self.assertEqual(res_patch.json()["application"]["status"], "ACCEPTED")

        # DELETE
        res_del = self.client.delete(f'/api/applications/{created_id}/')
        self.assertEqual(res_del.status_code, 200)
        self.assertFalse(Application.objects.filter(id=created_id).exists())

    # --------------------------------------------------------------------------
    # 2. JOB-NESTED ROUTES (Web & REST API)
    # --------------------------------------------------------------------------
    def test_job_nested_web_list(self):
        """GET /jobs/<job_id>/applications/ -> İlan altındaki başvurular."""
        res = self.client.get(f'/jobs/{self.job1.id}/applications/')
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'applications.html')
        self.assertContains(res, 'Zehra Başvuran')

    def test_job_nested_api_list(self):
        """GET /api/jobs/<job_id>/applications/ -> İlan altındaki başvurular JSON."""
        res = self.client.get(f'/api/jobs/{self.job1.id}/applications/')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["nested"], "job")
        self.assertEqual(data["count"], 1)

    def test_job_nested_api_create(self):
        """POST /api/jobs/<job_id>/applications/ -> İlan altına otomatik bağlı başvuru."""
        payload = {
            "applicant_id": self.candidate2.id,
            "cover_letter": "Job-nested API başvurusu."
        }
        res = self.client.post(
            f'/api/jobs/{self.job2.id}/applications/',
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        app_data = res.json()["application"]
        self.assertEqual(app_data["job_id"], self.job2.id)
        self.assertEqual(app_data["applicant_id"], self.candidate2.id)

    def test_job_nested_api_single_detail(self):
        """GET /api/jobs/<job_id>/applications/<id>/ -> Doğru ilana bağlıysa 200, değilse 404."""
        # Doğru ilan -> 200
        res_ok = self.client.get(f'/api/jobs/{self.job1.id}/applications/{self.app1.id}/')
        self.assertEqual(res_ok.status_code, 200)

        # Farklı ilan -> 404 (İlişki eşleşmiyor)
        res_mismatch = self.client.get(f'/api/jobs/{self.job2.id}/applications/{self.app1.id}/')
        self.assertEqual(res_mismatch.status_code, 404)

    def test_job_nested_api_delete(self):
        """DELETE /api/jobs/<job_id>/applications/<id>/"""
        res = self.client.delete(f'/api/jobs/{self.job1.id}/applications/{self.app1.id}/')
        self.assertEqual(res.status_code, 200)
        self.assertFalse(Application.objects.filter(id=self.app1.id).exists())

    # --------------------------------------------------------------------------
    # 3. USER-NESTED ROUTES (Web & REST API)
    # --------------------------------------------------------------------------
    def test_user_nested_web_list(self):
        """GET /users/<user_id>/applications/ -> Adayın kendi başvuruları."""
        res = self.client.get(f'/users/{self.candidate1.id}/applications/')
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'applications.html')
        self.assertContains(res, 'Backend Mühendisi')

    def test_user_nested_api_list(self):
        """GET /api/users/<user_id>/applications/ -> Adayın başvuruları JSON."""
        res = self.client.get(f'/api/users/{self.candidate1.id}/applications/')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["nested"], "user")
        self.assertEqual(data["count"], 1)

    def test_user_nested_api_create(self):
        """POST /api/users/<user_id>/applications/ -> Aday altına otomatik bağlı başvuru."""
        payload = {
            "job_id": self.job2.id,
            "cover_letter": "User-nested API başvurusu."
        }
        res = self.client.post(
            f'/api/users/{self.candidate2.id}/applications/',
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        app_data = res.json()["application"]
        self.assertEqual(app_data["applicant_id"], self.candidate2.id)
        self.assertEqual(app_data["job_id"], self.job2.id)

    def test_user_nested_api_single_detail(self):
        """GET /api/users/<user_id>/applications/<id>/ -> Doğru kullanıcıysa 200, değilse 404."""
        # Doğru aday -> 200
        res_ok = self.client.get(f'/api/users/{self.candidate1.id}/applications/{self.app1.id}/')
        self.assertEqual(res_ok.status_code, 200)

        # Farklı aday -> 404
        res_mismatch = self.client.get(f'/api/users/{self.candidate2.id}/applications/{self.app1.id}/')
        self.assertEqual(res_mismatch.status_code, 404)

    def test_user_nested_api_delete(self):
        """DELETE /api/users/<user_id>/applications/<id>/"""
        res = self.client.delete(f'/api/users/{self.candidate1.id}/applications/{self.app1.id}/')
        self.assertEqual(res.status_code, 200)
        self.assertFalse(Application.objects.filter(id=self.app1.id).exists())



