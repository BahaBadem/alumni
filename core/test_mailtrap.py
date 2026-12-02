import http.client
import json
from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.mail import EmailMessage, EmailMultiAlternatives
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.out_services.email_service import MailtrapError, MailtrapSandboxBackend
from core.services.notification_service import send_welcome_email
from core.services.registration_service import register_account


@override_settings(DEFAULT_FROM_EMAIL='Alumni Portal <noreply@alumni.example>')
class MailtrapBackendTests(SimpleTestCase):
    def setUp(self):
        self.network = patch('core.out_services.email_service.http.client.HTTPSConnection')
        self.connection_factory = self.network.start()
        self.addCleanup(self.network.stop)
        self.connection = self.connection_factory.return_value
        self.response = self.connection.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = b'{"success":true,"message_ids":["test-message"]}'
        self.backend = MailtrapSandboxBackend(api_token='unit-test-secret', inbox_id='12345', timeout='7')
        self.message = EmailMultiAlternatives(
            'Hoş geldin', 'Merhaba Deniz', to=['Deniz Kaya <deniz@example.com>'],
        )
        self.message.attach_alternative('<p>Merhaba Deniz</p>', 'text/html')

    def test_sends_authenticated_utf8_request_to_fixed_sandbox_host(self):
        self.assertEqual(self.backend.send_messages([self.message]), 1)
        self.connection_factory.assert_called_once_with('sandbox.api.mailtrap.io', timeout=7.0)
        args, kwargs = self.connection.request.call_args
        self.assertEqual(args, ('POST', '/api/send/12345'))
        self.assertEqual(kwargs['headers']['Authorization'], 'Bearer unit-test-secret')
        self.assertEqual(kwargs['headers']['Content-Type'], 'application/json')
        payload = json.loads(kwargs['body'])
        self.assertEqual(payload['from'], {'email': 'noreply@alumni.example', 'name': 'Alumni Portal'})
        self.assertEqual(payload['to'], [{'email': 'deniz@example.com', 'name': 'Deniz Kaya'}])
        self.assertEqual(payload['subject'], 'Hoş geldin')
        self.assertEqual(payload['text'], 'Merhaba Deniz')
        self.assertEqual(payload['html'], '<p>Merhaba Deniz</p>')
        self.connection.close.assert_called_once()

    def test_supports_html_only_cc_bcc_and_reply_to(self):
        self.message.content_subtype = 'html'
        self.message.body = '<p>HTML mesaj</p>'
        self.message.alternatives = []
        self.message.cc = ['copy@example.com']
        self.message.bcc = ['hidden@example.com']
        self.message.reply_to = ['reply@example.com']
        self.backend.send_messages([self.message])
        payload = json.loads(self.connection.request.call_args.kwargs['body'])
        self.assertNotIn('text', payload)
        self.assertEqual(payload['html'], '<p>HTML mesaj</p>')
        self.assertEqual(payload['cc'], [{'email': 'copy@example.com'}])
        self.assertEqual(payload['bcc'], [{'email': 'hidden@example.com'}])
        self.assertEqual(payload['reply_to'], {'email': 'reply@example.com'})

    def test_incomplete_or_unsafe_config_never_opens_network(self):
        for changes in (
            {'api_token': ''}, {'api_token': 'secret\r\nHeader: injected'},
            {'inbox_id': ''}, {'inbox_id': '../send'}, {'inbox_id': '0'},
            {'timeout': 'invalid'}, {'timeout': 0}, {'timeout': float('nan')},
        ):
            with self.subTest(changes=changes):
                backend = MailtrapSandboxBackend(**{
                    'api_token': 'unit-test-secret', 'inbox_id': '12345', **changes,
                })
                with self.assertRaises(MailtrapError) as raised:
                    backend.send_messages([self.message])
                self.assertNotIn('unit-test-secret', str(raised.exception))
        self.connection_factory.assert_not_called()

    def test_http_failures_are_sanitized_and_not_retried_or_redirected(self):
        for status in (302, 401, 403, 404, 422, 429, 503):
            with self.subTest(status=status):
                self.connection.request.reset_mock()
                self.response.status = status
                self.response.read.return_value = b'unit-test-secret provider debug data'
                with self.assertRaisesMessage(MailtrapError, f'HTTP {status}') as raised:
                    self.backend.send_messages([self.message])
                self.assertNotIn('unit-test-secret', str(raised.exception))
                self.connection.request.assert_called_once()

    def test_invalid_or_unsuccessful_provider_response_is_not_counted(self):
        for body in (b'not-json', b'[]', b'{"success":false}', b'{"success":"true"}'):
            with self.subTest(body=body):
                self.response.read.return_value = body
                with self.assertRaises(MailtrapError):
                    self.backend.send_messages([self.message])

    def test_connection_and_protocol_failures_are_sanitized(self):
        for error in (TimeoutError('unit-test-secret'), http.client.RemoteDisconnected('unit-test-secret')):
            with self.subTest(error=type(error).__name__):
                self.connection.request.side_effect = error
                with self.assertRaisesMessage(MailtrapError, 'bağlantısı kurulamadı') as raised:
                    self.backend.send_messages([self.message])
                self.assertNotIn('unit-test-secret', str(raised.exception))
        self.assertEqual(self.connection.close.call_count, 2)

    def test_header_injection_and_unsupported_attachments_fail_before_network(self):
        self.message.subject = 'Hoş geldin\nBcc: another@example.com'
        with self.assertRaises(MailtrapError):
            self.backend.send_messages([self.message])
        self.message.subject = 'Hoş geldin'
        self.message.attach('file.txt', 'content', 'text/plain')
        with self.assertRaises(MailtrapError):
            self.backend.send_messages([self.message])
        self.connection_factory.assert_not_called()

    def test_missing_recipients_and_silent_failure_return_zero(self):
        self.assertEqual(self.backend.send_messages([EmailMessage()]), 0)
        self.connection_factory.assert_not_called()
        self.backend.fail_silently = True
        self.response.status = 401
        self.assertEqual(self.backend.send_messages([self.message]), 0)

    @override_settings(MAILERS={
        'default': {
            'BACKEND': 'core.out_services.email_service.MailtrapSandboxBackend',
            'OPTIONS': {'api_token': 'unit-test-secret', 'inbox_id': '12345'},
        },
    })
    def test_django_mailers_use_the_sandbox_backend(self):
        self.assertEqual(self.message.send(using='default'), 1)
        self.connection.request.assert_called_once()


@override_settings(
    MAILTRAP_ENABLED=True,
    MAILERS={'default': {'BACKEND': 'django.core.mail.backends.locmem.EmailBackend'}},
    DEFAULT_FROM_EMAIL='Alumni Portal <noreply@alumni.example>',
)
class RegistrationEmailTests(TestCase):
    def setUp(self):
        self.values = {
            'name': 'Deniz Kaya', 'email': 'deniz@example.com',
            'birth_date': date(2005, 4, 12), 'city': 'İstanbul',
            'school': 'İstanbul Üniversitesi', 'requested_role': 'STUDENT',
            'password': 'Kampus!Baglari-4729',
        }

    def test_registration_mail_waits_for_successful_commit(self):
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            account = register_account(**self.values)
            self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(len(callbacks), 1)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ['deniz@example.com'])
        self.assertIn('Merhaba Deniz Kaya', message.body)
        self.assertIn('yönetici onayını bekliyor', message.body)
        self.assertNotIn(self.values['password'], message.body)
        self.assertEqual(account.portal_profile.membership_status, 'PENDING')

    def test_web_registration_triggers_one_email(self):
        payload = {key: value for key, value in self.values.items() if key != 'password'}
        payload['password1'] = payload['password2'] = self.values['password']
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('register'), payload)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)

    def test_outer_transaction_rollback_discards_email(self):
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            with self.assertRaises(IntegrityError):
                with transaction.atomic():
                    register_account(**self.values)
                    raise IntegrityError('outer transaction failed')
        self.assertEqual(callbacks, [])
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(get_user_model().objects.exists())

    def test_provider_failure_does_not_break_signup_or_leak_details(self):
        with patch('core.services.notification_service.EmailMultiAlternatives.send', side_effect=MailtrapError('private-token')):
            with self.assertLogs('core.services.notification_service', level='WARNING') as logs:
                with self.captureOnCommitCallbacks(execute=True):
                    account = register_account(**self.values)
        self.assertTrue(get_user_model().objects.filter(pk=account.pk).exists())
        self.assertEqual(account.portal_profile.membership_status, 'PENDING')
        self.assertNotIn('private-token', ''.join(logs.output))
        self.assertNotIn(self.values['email'], ''.join(logs.output))

    @override_settings(MAILTRAP_ENABLED=False)
    def test_disabled_integration_does_not_send(self):
        with self.captureOnCommitCallbacks(execute=True):
            register_account(**self.values)
        self.assertEqual(len(mail.outbox), 0)

    def test_html_escapes_names_and_plain_text_preserves_them(self):
        self.assertTrue(send_welcome_email(name='<Deniz & Ekin>', email='deniz@example.com'))
        self.assertIn('<Deniz & Ekin>', mail.outbox[0].body)
        self.assertIn('&lt;Deniz &amp; Ekin&gt;', mail.outbox[0].alternatives[0].content)

    def test_management_command_sends_sandbox_test(self):
        output = StringIO()
        call_command('send_test_email', to='test@example.com', stdout=output)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['test@example.com'])
        self.assertIn('Sandbox kutusuna gönderildi', output.getvalue())

    def test_management_command_reports_failure_without_success(self):
        output = StringIO()
        with patch('core.management.commands.send_test_email.EmailMultiAlternatives.send', side_effect=MailtrapError('API erişimi reddedildi.')):
            with self.assertRaisesMessage(CommandError, 'API erişimi reddedildi'):
                call_command('send_test_email', stdout=output)
        self.assertEqual(output.getvalue(), '')

    def test_management_command_rejects_invalid_recipient(self):
        with self.assertRaisesMessage(CommandError, 'Geçerli bir alıcı'):
            call_command('send_test_email', to='not-an-email')
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(MAILTRAP_ENABLED=False)
    def test_management_command_requires_explicit_sandbox_enablement(self):
        with self.assertRaisesMessage(CommandError, 'MAILTRAP_ENABLED=True'):
            call_command('send_test_email')
