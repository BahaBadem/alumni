import json
import re
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import URLPattern, get_resolver, reverse

from core.models import Announcement, UserProfile
from core.services.admin_service import ensure_admin_group


class AuthMiddlewareTestCase(TestCase):
    def setUp(self):
        self.account = get_user_model().objects.create_user(username='middleware-member')

    def test_public_pages_and_health_aliases_stay_accessible(self):
        for route in (
            '/', '/about/', '/about', '/register/', '/login/',
            '/hello/', '/hello/Deniz/', '/sum/2/3/', '/sum/2/3',
            '/api/health/', '/api/health', '/api/healt/', '/api/healt',
            '/api/swagger/', '/api/swagger', '/api/swagger.json',
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 200)

    def test_all_protected_route_aliases_reject_anonymous_reads_and_writes(self):
        for pattern in get_resolver().url_patterns:
            if not isinstance(pattern, URLPattern) or not getattr(pattern.callback, 'login_required', True):
                continue
            route = '/' + re.sub(r'<int:[^>]+>', '1', str(pattern.pattern))
            for method in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
                with self.subTest(route=route, method=method):
                    response = self.client.generic(method, route)
                    self.assertEqual(response.status_code, 401 if route.startswith('/api/') else 302)
                    self.assertIn('no-store', response.headers['Cache-Control'])
        self.assertFalse(UserProfile.objects.exists())
        self.assertFalse(Announcement.objects.exists())

    def test_web_redirect_preserves_original_url_and_query(self):
        response = self.client.get('/users/14/jobs/', {'q': 'python', 'city': 'İstanbul'})
        target = urlsplit(response.url)
        self.assertEqual(target.path, reverse('login'))
        self.assertEqual(parse_qs(target.query)['next'], ['/users/14/jobs/?q=python&city=%C4%B0stanbul'])

    def test_api_returns_json_401_without_redirect_or_login_html(self):
        response = self.client.get('/api/users/', HTTP_ACCEPT='text/html')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {'status': 'error', 'message': 'Bu işlem için giriş yapmalısınız.'})
        self.assertNotIn('Location', response.headers)
        self.assertNotIn(b'<html', response.content)

    def test_unknown_routes_keep_web_and_api_404_responses(self):
        self.assertContains(self.client.get('/olmayan-sayfa/'), 'Sayfa bulunamadı', status_code=404)
        response = self.client.get('/api/olmayan-rota/')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()['message'], 'İstenen API adresi bulunamadı.')

    def test_prefixes_headers_and_query_parameters_do_not_bypass_auth(self):
        for route in ('/api/users/?user_id=1', '/users/?next=/login/', '/api/jobs/?public=true'):
            response = self.client.get(route, HTTP_AUTHORIZATION='Bearer invented', HTTP_X_USER_ID='1')
            self.assertEqual(response.status_code, 401 if route.startswith('/api/') else 302)
        for route in ('/login-extra/', '/register/users/', '/api/health/users/', '/static/api/users/'):
            self.assertEqual(self.client.get(route).status_code, 404)

    def test_ungrouped_account_can_read_portal_but_not_use_management_apis(self):
        self.client.force_login(self.account)
        for route in ('/users/', '/announcements/', '/jobs/', '/applications/', '/account/', '/api/users/', '/api/jobs/', '/api/applications/'):
            with self.subTest(route=route):
                response = self.client.get(route)
                readable = {'/users/', '/announcements/', '/jobs/', '/account/'}
                self.assertEqual(response.status_code, 200 if route in readable else 403)
                self.assertIn('no-store', response.headers['Cache-Control'])

    def test_disabled_or_logged_out_session_cannot_access_protected_routes(self):
        self.client.force_login(self.account)
        self.account.is_active = False
        self.account.save(update_fields=['is_active'])
        self.assertEqual(self.client.get('/api/users/').status_code, 401)
        self.assertEqual(self.client.get('/users/').status_code, 302)
        self.client.logout()
        self.assertEqual(self.client.get('/api/users/').status_code, 401)

    def test_admin_keeps_its_own_login_and_staff_check(self):
        response = self.client.get('/admin/')
        self.assertEqual(urlsplit(response.url).path, reverse('admin:login'))
        self.assertEqual(self.client.get(reverse('admin:login')).status_code, 200)
        self.client.force_login(self.account)
        response = self.client.get('/admin/')
        self.assertEqual(urlsplit(response.url).path, reverse('admin:login'))

    def test_login_returns_to_the_protected_page(self):
        self.account.groups.add(Group.objects.create(name='STUDENT'))
        self.account.set_password('Guvenli!Oturum-5286')
        self.account.save(update_fields=['password'])
        destination = '/jobs/?q=python'
        response = self.client.post(reverse('login'), {
            'username': self.account.username + '@example.com', 'password': 'wrong', 'next': destination,
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.account.username = self.account.email = 'middleware@example.com'
        self.account.save(update_fields=['username', 'email'])
        response = self.client.post(reverse('login'), {
            'username': self.account.email, 'password': 'Guvenli!Oturum-5286', 'next': destination,
        })
        self.assertRedirects(response, destination)


class SessionCsrfTestCase(TestCase):
    def setUp(self):
        self.account = get_user_model().objects.create_user(username='csrf-admin', is_staff=True)
        self.account.groups.add(ensure_admin_group())
        self.client = Client(enforce_csrf_checks=True)
        self.payload = {'name': 'Test Üye', 'birth_date': '2000-05-12', 'city': 'İstanbul', 'school': 'Test Üniversitesi'}

    def test_anonymous_api_write_returns_401_before_csrf_check(self):
        response = self.client.post('/api/users/', self.payload)
        self.assertEqual(response.status_code, 401)
        self.assertFalse(UserProfile.objects.exists())

    def test_authenticated_writes_require_csrf_across_all_modules(self):
        self.client.force_login(self.account)
        for method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            for route in ('/api/users/', '/api/announcements/', '/api/jobs/', '/api/applications/'):
                with self.subTest(method=method, route=route):
                    response = self.client.generic(method, route, data='{}', content_type='application/json')
                    self.assertEqual(response.status_code, 403)
                    self.assertEqual(response.json()['status'], 'error')
                    self.assertIn('no-store', response.headers['Cache-Control'])
        self.assertEqual(self.client.post('/announcements/create/', {}).status_code, 403)
        self.assertFalse(UserProfile.objects.exists())

    def test_valid_csrf_token_allows_api_create_update_and_delete(self):
        self.client.force_login(self.account)
        page = self.client.get('/users/')
        self.assertContains(page, 'csrfmiddlewaretoken')
        token = self.client.cookies['csrftoken'].value
        response = self.client.post('/api/users/', self.payload, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 201)
        user_id = response.json()['user']['id']
        for method, payload in (('PUT', {**self.payload, 'city': 'Ankara'}), ('PATCH', {'city': 'İzmir'}), ('DELETE', {})):
            response = self.client.generic(
                method, f'/api/users/{user_id}/', data=json.dumps(payload),
                content_type='application/json', HTTP_X_CSRFTOKEN=token,
            )
            self.assertEqual(response.status_code, 200)
        self.assertFalse(UserProfile.objects.exists())

    def test_valid_token_allows_announcement_create_and_delete_forms(self):
        self.client.force_login(self.account)
        self.client.get('/announcements/')
        token = self.client.cookies['csrftoken'].value
        response = self.client.post('/announcements/create/', {
            'title': 'Kampüs Buluşması', 'content': 'Yeni dönem kampüs buluşmasına davetlisiniz.',
            'author': 'Test Birimi', 'csrfmiddlewaretoken': token,
        })
        self.assertIn(response.status_code, (200, 201, 302))
        announcement = Announcement.objects.get()
        response = self.client.post(f'/announcements/{announcement.pk}/delete/', {
            '_method': 'DELETE', 'csrfmiddlewaretoken': token,
        })
        self.assertIn(response.status_code, (200, 302))
        self.assertFalse(Announcement.objects.exists())

    def test_swagger_sets_csrf_cookie_and_describes_session_security(self):
        self.assertEqual(self.client.get('/api/swagger/').status_code, 200)
        self.assertIn('csrftoken', self.client.cookies)
        spec = self.client.get('/api/swagger.json').json()
        self.assertEqual(spec['security'], [{'sessionAuth': []}])
        self.assertEqual(spec['paths']['/api/healt/']['get']['security'], [])
        self.assertEqual(spec['components']['securitySchemes']['csrfToken']['name'], 'X-CSRFToken')
        for route, path_item in spec['paths'].items():
            for method, operation in path_item.items():
                if method not in ('get', 'post', 'put', 'patch', 'delete') or route == '/api/healt/':
                    continue
                response_ref = operation['responses']['401']['$ref'].rsplit('/', 1)[-1]
                self.assertIn(response_ref, spec['components']['responses'])
                if method != 'get':
                    self.assertIn('403', operation['responses'])

    def test_multipart_api_payloads_work_with_csrf(self):
        self.client.force_login(self.account)
        self.client.get('/users/')
        token = self.client.cookies['csrftoken'].value
        user = self.client.post('/api/users/', self.payload, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(user.status_code, 201)
        announcement = self.client.post('/api/announcements/', {
            'title': 'Kampüs haberi', 'content': 'Bu bir kampüs duyurusudur.', 'author': 'Test Birimi',
        }, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(announcement.status_code, 201)
        job = self.client.post('/api/jobs/', {
            'title': 'Yazılım Stajı', 'company_name': 'Test Şirketi', 'contact_email': 'test@example.com',
        }, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(job.status_code, 201)
        application = self.client.post('/api/applications/', {
            'job_id': job.json()['job_posting']['id'], 'applicant_id': user.json()['user']['id'],
        }, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(application.status_code, 201)
        self.assertEqual(self.client.post('/api/users/', {}, HTTP_X_CSRFTOKEN=token).status_code, 400)

    def test_get_requests_cannot_trigger_explicit_mutation_routes(self):
        self.client.force_login(self.account)
        user = UserProfile.objects.create(**{**self.payload, 'birth_date': '2000-05-12'})
        for route in (
            f'/users/{user.pk}/delete/', f'/users/{user.pk}/update/',
            '/api/users/create/', f'/api/users/{user.pk}/update/',
            f'/api/users/{user.pk}/patch/', f'/api/users/{user.pk}/delete/',
            '/applications/1/delete/',
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 405)
        self.assertTrue(UserProfile.objects.filter(pk=user.pk).exists())
