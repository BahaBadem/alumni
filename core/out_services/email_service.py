"""Django e-postalarını yalnızca Mailtrap Sandbox HTTP API'sine gönderir."""

import http.client
import json
import math
from email.utils import parseaddr

from django.core.exceptions import ValidationError
from django.core.mail.backends.base import BaseEmailBackend
from django.core.validators import validate_email


class MailtrapError(Exception):
    """Sağlayıcının hassas yanıtını içermeyen gönderim hatası."""


class MailtrapSandboxBackend(BaseEmailBackend):
    """Sabit Sandbox adresi; yönlendirme ve otomatik tekrar deneme yapmaz."""

    def __init__(self, *, api_token='', inbox_id='', timeout=10, fail_silently=False, **kwargs):
        super().__init__(**kwargs)
        self.api_token = str(api_token).strip()
        self.inbox_id = str(inbox_id).strip()
        self.timeout = timeout
        self.fail_silently = fail_silently

    def _validate_config(self):
        if not self.api_token or '\r' in self.api_token or '\n' in self.api_token:
            raise MailtrapError('MAILTRAP_API_TOKEN eksik veya geçersiz.')
        if not self.inbox_id.isascii() or not self.inbox_id.isdecimal() or int(self.inbox_id) <= 0:
            raise MailtrapError('MAILTRAP_INBOX_ID için Sandbox kutusunun sayısal ID değerini girin.')
        try:
            timeout = float(self.timeout)
        except (TypeError, ValueError):
            raise MailtrapError('MAILTRAP_TIMEOUT pozitif bir saniye değeri olmalı.') from None
        if not math.isfinite(timeout) or timeout <= 0 or timeout > 60:
            raise MailtrapError('MAILTRAP_TIMEOUT 0 ile 60 saniye arasında olmalı.')
        return timeout

    @staticmethod
    def _address(value):
        try:
            name, address = parseaddr(value)
            validate_email(address)
        except (ValueError, TypeError, ValidationError):
            raise MailtrapError('Gönderen veya alıcı e-posta adresi geçersiz.') from None
        result = {'email': address}
        if name:
            result['name'] = name
        return result

    def _payload(self, message):
        # Django/Python'un konu ve adres başlıklarındaki satır sonu kontrolünü uygula.
        try:
            message.message()
        except (ValueError, TypeError):
            raise MailtrapError('E-posta başlıkları geçersiz.') from None
        if message.attachments:
            raise MailtrapError('Sandbox adaptörü yalnızca metin ve HTML e-posta destekliyor.')
        if not message.to:
            raise MailtrapError('En az bir ana alıcı (to) gerekli.')
        payload = {
            'from': self._address(message.from_email),
            'to': [self._address(address) for address in message.to],
            'subject': message.subject,
            'category': 'Alumni Portal',
        }
        if message.body:
            payload['html' if message.content_subtype == 'html' else 'text'] = message.body
        for alternative in getattr(message, 'alternatives', ()):
            if alternative.mimetype == 'text/html':
                payload['html'] = alternative.content
        for field in ('cc', 'bcc'):
            if addresses := getattr(message, field):
                payload[field] = [self._address(address) for address in addresses]
        if message.reply_to:
            if len(message.reply_to) != 1:
                raise MailtrapError('Sandbox adaptörü tek bir reply_to adresi destekliyor.')
            payload['reply_to'] = self._address(message.reply_to[0])
        if not payload.get('text') and not payload.get('html'):
            raise MailtrapError('E-posta içeriği boş olamaz.')
        return payload

    def _send(self, message):
        timeout = self._validate_config()
        payload = self._payload(message)
        connection = http.client.HTTPSConnection('sandbox.api.mailtrap.io', timeout=timeout)
        try:
            connection.request(
                'POST', f'/api/send/{self.inbox_id}',
                body=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                headers={
                    'Authorization': f'Bearer {self.api_token}',
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                },
            )
            response = connection.getresponse()
            if not 200 <= response.status < 300:
                if response.status in (401, 403):
                    reason = 'API token ve Sandbox erişim izinlerini kontrol edin.'
                elif response.status == 404:
                    reason = 'Sandbox kutu ID değerini kontrol edin.'
                elif response.status == 429:
                    reason = 'Sandbox gönderim limiti aşıldı; daha sonra tekrar deneyin.'
                else:
                    reason = 'Sandbox isteği kabul edilmedi.'
                raise MailtrapError(f'Mailtrap HTTP {response.status}: {reason}')
            try:
                result = json.loads(response.read(1024 * 1024))
            except (ValueError, UnicodeError):
                raise MailtrapError('Mailtrap geçerli bir JSON yanıtı döndürmedi.') from None
            if not isinstance(result, dict) or result.get('success') is not True:
                raise MailtrapError('Mailtrap gönderimi onaylamadı.')
        except (OSError, http.client.HTTPException):
            raise MailtrapError('Mailtrap Sandbox bağlantısı kurulamadı veya zaman aşımına uğradı.') from None
        finally:
            connection.close()

    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages or ():
            if not message.recipients():
                continue
            try:
                self._send(message)
            except MailtrapError:
                if not self.fail_silently:
                    raise
            else:
                sent += 1
        return sent
