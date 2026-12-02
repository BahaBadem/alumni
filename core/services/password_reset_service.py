"""Parola sıfırlama talepleri; Django'nun süreli token mekanizmasını kullanır."""

from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse
from django.utils.crypto import salted_hmac
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from core.services.notification_service import send_password_reset_email


def _site_origin():
    """İstek Host başlığını kullanmadan güvenilir bağlantı kökünü alır."""
    origin = settings.PUBLIC_SITE_URL.rstrip('/')
    try:
        parsed = urlsplit(origin)
        valid = (
            parsed.scheme in ('http', 'https') and parsed.hostname and parsed.port != 0
            and not parsed.username and not parsed.password
            and not parsed.path and not parsed.query and not parsed.fragment
            and not any(character.isspace() for character in origin)
        )
    except ValueError:
        valid = False
    if not valid:
        raise ImproperlyConfigured('PUBLIC_SITE_URL geçerli bir http(s) site adresi olmalı; yol, sorgu veya kullanıcı bilgisi içeremez.')
    return origin


def request_password_reset(email):
    """Kayıtlı, aktif ve kullanılabilir parolası olan hesaplara mesaj üretir.

    Sonuç döndürülmez: controller her geçerli e-posta talebine aynı yanıtı verir.
    """
    if not settings.MAILTRAP_ENABLED:
        return
    origin = _site_origin()
    email = email.strip().lower()
    key = 'password-reset:' + salted_hmac('portal.password-reset', email).hexdigest()
    if not cache.add(key, True, timeout=60):
        return
    # Django'nun aktif hesap, kullanılabilir parola ve Unicode e-posta kuralları.
    for account in PasswordResetForm().get_users(email):
        path = reverse('password_reset_confirm', kwargs={
            'uidb64': urlsafe_base64_encode(force_bytes(account.pk)),
            'token': default_token_generator.make_token(account),
        })
        send_password_reset_email(
            name=account.first_name or 'Alumni üyesi', email=account.email,
            reset_url=origin + path,
        )
