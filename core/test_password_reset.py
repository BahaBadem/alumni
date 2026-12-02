import logging
import re
from datetime import datetime, timedelta
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from core.logging_filters import ResetTokenLogFilter
from core.out_services.email_service import MailtrapError
from core.services.password_reset_service import request_password_reset


@override_settings(
    MAILTRAP_ENABLED=True,
    MAILERS={'default': {'BACKEND': 'django.core.mail.backends.locmem.EmailBackend'}},
    PUBLIC_SITE_URL='https://portal.example.com',
    PASSWORD_RESET_TIMEOUT=3600,
)
class PasswordResetTests(TestCase):
    password = 'Kampus!Guvenlik-4729'
    new_password = 'Yenilendi!Hesabim-8274'

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.account = get_user_model().objects.create_user(
            username='deniz@example.com', email='deniz@example.com',
            first_name='Deniz Kaya', password=self.password,
        )

    def request_reset(self, email='deniz@example.com', **kwargs):
        return self.client.post(reverse('password_reset'), {'email': email}, **kwargs)

    def reset_url(self):
        return re.search(r'https://portal\.example\.com/reset/[^\s]+', mail.outbox[-1].body).group(0)

    def open_form(self):
        return self.client.get(urlsplit(self.reset_url()).path, follow=True)

    def test_login_has_forgot_password_link_and_pages_are_public(self):
        self.assertContains(self.client.get(reverse('login')), reverse('password_reset'))
        for name in ('password_reset', 'password_reset_done', 'password_reset_complete'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertIn('no-store', response.headers['Cache-Control'])
            self.assertEqual(response.headers['Referrer-Policy'], 'no-referrer')
        self.assertContains(self.client.get(reverse('password_reset')), 'name="email"')

    def test_known_email_gets_text_html_reset_link_without_changing_password(self):
        response = self.request_reset('  DENIZ@EXAMPLE.COM  ')
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ['deniz@example.com'])
        self.assertIn('Merhaba Deniz Kaya', message.body)
        self.assertIn('60 dakika', message.body)
        self.assertNotIn(self.password, message.body)
        self.assertIn(self.reset_url(), message.alternatives[0].content)
        self.account.refresh_from_db()
        self.assertTrue(self.account.check_password(self.password))

    def test_unknown_inactive_and_unusable_accounts_have_same_response_without_email(self):
        expected = self.request_reset()
        expected_page = self.client.get(expected.url).content
        mail.outbox.clear()
        inactive = get_user_model().objects.create_user(username='disabled', email='disabled@example.com', password=self.password, is_active=False)
        unusable = get_user_model().objects.create_user(username='external', email='external@example.com')
        for email in ('missing@example.com', inactive.email, unusable.email):
            with self.subTest(email=email):
                response = self.request_reset(email)
                self.assertEqual((response.status_code, response.url), (expected.status_code, expected.url))
                self.assertEqual(self.client.get(response.url).content, expected_page)
        self.assertEqual(len(mail.outbox), 0)

    def test_malformed_email_displays_error_and_sends_nothing(self):
        response = self.request_reset('not-an-email')
        self.assertContains(response, 'Geçerli bir e-posta adresi gir.')
        self.assertEqual(len(mail.outbox), 0)

    def test_reset_link_uses_trusted_origin_instead_of_host_or_forwarded_headers(self):
        with override_settings(ALLOWED_HOSTS=['*']):
            self.request_reset(HTTP_HOST='attacker.example', HTTP_X_FORWARDED_HOST='other.example', HTTP_X_FORWARDED_PROTO='http')
        self.assertTrue(self.reset_url().startswith('https://portal.example.com/'))
        self.assertNotIn('attacker.example', mail.outbox[0].body)
        self.assertNotIn('other.example', mail.outbox[0].body)

    def test_valid_link_redirects_to_token_free_form_and_resets_once(self):
        self.request_reset()
        original_path = urlsplit(self.reset_url()).path
        response = self.client.get(original_path)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.endswith('/set-password/'))
        form = self.client.get(response.url)
        self.assertTrue(form.context['validlink'])
        self.assertNotContains(form, original_path)
        response = self.client.post(response.url, {
            'new_password1': self.new_password, 'new_password2': self.new_password,
        })
        self.assertRedirects(response, reverse('password_reset_complete'))
        self.account.refresh_from_db()
        self.assertTrue(self.account.check_password(self.new_password))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertFalse(self.client.get(original_path).context['validlink'])
        login = self.client.post(reverse('login'), {'username': self.account.email, 'password': self.new_password})
        self.assertRedirects(login, reverse('account'))

    def test_mismatched_weak_or_overlong_password_is_rejected_and_never_echoed(self):
        self.request_reset()
        form = self.open_form()
        path = form.request['PATH_INFO']
        for password1, password2 in (
            (self.new_password, 'Farkli!Parola-4816'), ('12345678', '12345678'), ('X' * 129, 'X' * 129),
        ):
            with self.subTest(length=len(password1)):
                response = self.client.post(path, {'new_password1': password1, 'new_password2': password2})
                self.assertTrue(response.context['form'].errors)
                self.assertNotContains(response, f'value="{password1}"')
                self.account.refresh_from_db()
                self.assertTrue(self.account.check_password(self.password))

    def test_expired_token_is_rejected(self):
        issued = datetime(2026, 12, 2, 12, 0, 0)
        with patch.object(default_token_generator, '_now', return_value=issued):
            self.request_reset()
        with patch.object(default_token_generator, '_now', return_value=issued + timedelta(seconds=3601)):
            response = self.client.get(urlsplit(self.reset_url()).path)
        self.assertFalse(response.context['validlink'])
        self.assertNotContains(response, 'name="new_password1"')

    def test_tampered_token_and_unknown_user_are_rejected(self):
        self.request_reset()
        path = urlsplit(self.reset_url()).path
        parts = path.strip('/').split('/')
        token = parts[2]
        altered = token[:-1] + ('1' if token[-1] != '1' else '2')
        for candidate in (path.replace(token, altered), '/reset/invalid/invalid/', '/reset/OTk5OTk5/invalid/'):
            self.assertFalse(self.client.get(candidate).context['validlink'])

    def test_token_cannot_be_used_for_another_account(self):
        other = get_user_model().objects.create_user(username='other', email='other@example.com', password=self.password)
        self.request_reset()
        path = urlsplit(self.reset_url()).path
        uid = path.strip('/').split('/')[1]
        other_uid = urlsafe_base64_encode(force_bytes(other.pk))
        self.assertFalse(self.client.get(path.replace(f'/{uid}/', f'/{other_uid}/')).context['validlink'])

    def test_account_disabled_after_email_cannot_reset(self):
        self.request_reset()
        self.account.is_active = False
        self.account.save(update_fields=['is_active'])
        self.assertFalse(self.client.get(urlsplit(self.reset_url()).path).context['validlink'])

    def test_reset_invalidates_other_login_sessions(self):
        other_client = Client()
        other_client.force_login(self.account)
        self.request_reset()
        form = self.open_form()
        self.client.post(form.request['PATH_INFO'], {'new_password1': self.new_password, 'new_password2': self.new_password})
        self.assertEqual(other_client.get(reverse('account')).status_code, 302)

    def test_request_and_confirmation_require_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        self.assertEqual(csrf_client.post(reverse('password_reset'), {'email': self.account.email}).status_code, 403)
        csrf_client.get(reverse('password_reset'))
        csrf_token = csrf_client.cookies['csrftoken'].value
        response = csrf_client.post(reverse('password_reset'), {'email': self.account.email, 'csrfmiddlewaretoken': csrf_token})
        self.assertEqual(response.status_code, 302)
        form = csrf_client.get(urlsplit(self.reset_url()).path, follow=True)
        self.assertEqual(csrf_client.post(form.request['PATH_INFO'], {'new_password1': self.new_password, 'new_password2': self.new_password}).status_code, 403)
        response = csrf_client.post(form.request['PATH_INFO'], {
            'new_password1': self.new_password, 'new_password2': self.new_password,
            'csrfmiddlewaretoken': csrf_client.cookies['csrftoken'].value,
        })
        self.assertRedirects(response, reverse('password_reset_complete'))

    def test_repeated_requests_are_cooled_down_without_exposing_the_account(self):
        response = self.request_reset()
        repeated = self.request_reset('DENIZ@example.com')
        self.assertEqual((response.status_code, response.url), (repeated.status_code, repeated.url))
        self.assertEqual(len(mail.outbox), 1)
        cache.clear()
        self.request_reset()
        self.assertEqual(len(mail.outbox), 2)

    def test_provider_failure_has_generic_response_and_logs_no_email_or_token(self):
        with patch('core.services.notification_service.EmailMultiAlternatives.send', side_effect=MailtrapError('private-token')):
            with self.assertLogs('core.services.notification_service', level='WARNING') as logs:
                response = self.request_reset()
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertNotIn('private-token', ''.join(logs.output))
        self.assertNotIn(self.account.email, ''.join(logs.output))
        self.account.refresh_from_db()
        self.assertTrue(self.account.check_password(self.password))

    @override_settings(MAILTRAP_ENABLED=False)
    def test_disabled_integration_does_not_send(self):
        self.assertRedirects(self.request_reset(), reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)

    def test_password_reset_get_does_not_send_and_other_methods_are_rejected(self):
        self.client.get(reverse('password_reset'), {'email': self.account.email})
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(self.client.put(reverse('password_reset'), {}).status_code, 405)

    def test_token_is_redacted_from_request_logs(self):
        self.request_reset()
        path = urlsplit(self.reset_url()).path
        token = path.strip('/').split('/')[-1]
        with self.assertLogs('core.middleware', level='INFO') as logs:
            self.client.get(path)
        self.assertNotIn(token, ''.join(logs.output))
        self.assertIn('[hidden]', ''.join(logs.output))

    def test_invalid_public_origin_fails_before_email_generation(self):
        for origin in ('https://attacker@example.com', 'javascript:alert(1)', 'https://portal.example.com/path', 'https://portal.example.com/?query=true'):
            with self.subTest(origin=origin), override_settings(PUBLIC_SITE_URL=origin):
                with self.assertRaises(ImproperlyConfigured):
                    request_password_reset(self.account.email)
        self.assertEqual(len(mail.outbox), 0)


class ResetTokenLogFilterTests(SimpleTestCase):
    def test_redacts_django_server_and_request_logger_arguments(self):
        for message, arguments in (
            ('%s', ('GET /reset/MQ/secret-token/?next=/ HTTP/1.1',)),
            ('Not Found: %s', ('/reset/MQ/secret-token/',)),
            ('GET /reset/MQ/secret-token/', ()),
        ):
            record = logging.LogRecord('django.server', logging.INFO, '', 0, message, arguments, None)
            ResetTokenLogFilter().filter(record)
            self.assertNotIn('secret-token', record.getMessage())
            self.assertIn('[hidden]', record.getMessage())
