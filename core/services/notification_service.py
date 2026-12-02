"""İş akışlarının e-posta içeriği; sağlayıcı erişimi Out Services katmanında."""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from core.out_services.email_service import MailtrapError


logger = logging.getLogger(__name__)


def _send_notification(*, subject, text_template, html_template, context, email, failure_message):
    """Sağlayıcı hatasını ve hassas içeriği kullanıcıya/loglara taşımaz."""
    if not settings.MAILTRAP_ENABLED:
        return False
    message = EmailMultiAlternatives(
        subject=subject,
        body=render_to_string(text_template, context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
    )
    message.attach_alternative(render_to_string(html_template, context), 'text/html')
    try:
        sent = message.send(using='default')
    except MailtrapError:
        logger.warning(failure_message)
        return False
    if sent != 1:
        logger.warning(failure_message)
        return False
    return True


def send_welcome_email(*, name, email):
    """Gönderim hatası hesap kaydını bozmaz."""
    return _send_notification(
        subject='Alumni Portal’a hoş geldin',
        text_template='emails/welcome.txt', html_template='emails/welcome.html',
        context={'name': name}, email=email,
        failure_message='Kayıt bildirimi Mailtrap Sandbox tarafından gönderilemedi; hesap kaydı korundu.',
    )


def send_password_reset_email(*, name, email, reset_url):
    return _send_notification(
        subject='Alumni Portal — Şifreni sıfırla',
        text_template='emails/password_reset.txt', html_template='emails/password_reset.html',
        context={
            'name': name, 'reset_url': reset_url,
            'valid_minutes': settings.PASSWORD_RESET_TIMEOUT // 60,
        },
        email=email,
        failure_message='Parola sıfırlama bildirimi Mailtrap Sandbox tarafından gönderilemedi.',
    )
