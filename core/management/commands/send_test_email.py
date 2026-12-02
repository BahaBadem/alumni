"""Mailtrap Sandbox entegrasyonunu gerçek sağlayıcıyla kontrol eder."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from core.out_services.email_service import MailtrapError


class Command(BaseCommand):
    help = 'Mailtrap Sandbox kutusuna bir entegrasyon test e-postası gönderir.'

    def add_arguments(self, parser):
        parser.add_argument('--to', default='sandbox-test@example.com', help='Sandbox mesajında görünecek alıcı.')

    def handle(self, *args, **options):
        if not settings.MAILTRAP_ENABLED:
            raise CommandError('Önce .env içinde MAILTRAP_ENABLED=True ayarlayın.')
        try:
            validate_email(options['to'])
        except ValidationError:
            raise CommandError('Geçerli bir alıcı e-posta adresi girin.') from None
        message = EmailMultiAlternatives(
            subject='Alumni Portal — Mailtrap Sandbox bağlantı testi',
            body='Alumni Portal, Mailtrap Sandbox API bağlantı testi başarılı.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[options['to']],
        )
        message.attach_alternative('<h1>Alumni Portal</h1><p>Mailtrap Sandbox API bağlantı testi başarılı.</p>', 'text/html')
        try:
            sent = message.send(using='default')
        except MailtrapError as error:
            raise CommandError(str(error)) from None
        if sent != 1:
            raise CommandError('Mailtrap gönderimi onaylamadı.')
        self.stdout.write(self.style.SUCCESS('Test e-postası Mailtrap Sandbox kutusuna gönderildi.'))
