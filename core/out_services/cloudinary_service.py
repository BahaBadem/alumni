"""Cloudinary imzalı yükleme/silme API adaptörü; kimlik bilgileri sunucuda kalır."""

import hashlib
import http.client
import json
import math
import re
import time
from urllib.parse import urlencode
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError


MAX_AVATAR_BYTES = 5 * 1024 * 1024


class CloudinaryError(Exception):
    """Sağlayıcının hassas yanıtını içermeyen hata."""


def validate_image_file(upload):
    if upload.size > MAX_AVATAR_BYTES:
        raise ValidationError('Fotoğraf en fazla 5 MB olabilir.')
    upload.seek(0)
    content = upload.read(MAX_AVATAR_BYTES + 1)
    upload.seek(0)
    if not content or len(content) > MAX_AVATAR_BYTES:
        raise ValidationError('Boş dosya veya 5 MB üzerindeki fotoğraflar yüklenemez.')
    if content.startswith(b'\x89PNG\r\n\x1a\n'):
        kind, mime = 'png', 'image/png'
    elif content.startswith(b'\xff\xd8\xff'):
        kind, mime = 'jpg', 'image/jpeg'
    elif content[:4] == b'RIFF' and content[8:12] == b'WEBP':
        kind, mime = 'webp', 'image/webp'
    else:
        raise ValidationError('JPG, PNG veya WebP biçiminde bir fotoğraf seç.')
    # Tam görsel çözümleme/doğrulama ayrıca Cloudinary image/upload üzerinde yapılır.
    return content, kind, mime


def _config():
    cloud = settings.CLOUDINARY_CLOUD_NAME
    key = settings.CLOUDINARY_API_KEY
    secret = settings.CLOUDINARY_API_SECRET
    if not settings.CLOUDINARY_ENABLED or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', cloud) or not key or not secret:
        raise CloudinaryError('Fotoğraf yükleme servisi henüz yapılandırılmadı.')
    try:
        timeout = float(settings.CLOUDINARY_TIMEOUT)
    except (ValueError, TypeError):
        raise CloudinaryError('Fotoğraf yükleme servisi yapılandırması geçersiz.') from None
    if not math.isfinite(timeout) or not 0 < timeout <= 60:
        raise CloudinaryError('Fotoğraf yükleme servisi yapılandırması geçersiz.')
    return cloud, key, secret, timeout


def _signed_fields(params, key, secret):
    serialized = '&'.join(f'{name}={value}' for name, value in sorted(params.items()))
    return {**params, 'api_key': key, 'signature': hashlib.sha256((serialized + secret).encode()).hexdigest()}


def _request(cloud, action, body, content_type, timeout):
    connection = http.client.HTTPSConnection('api.cloudinary.com', timeout=timeout)
    try:
        connection.request('POST', f'/v1_1/{cloud}/image/{action}', body=body,
                           headers={'Content-Type': content_type, 'Accept': 'application/json'})
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise CloudinaryError(f'Fotoğraf servisi isteği tamamlayamadı (HTTP {response.status}).')
        try:
            result = json.loads(response.read(1024 * 1024))
        except (ValueError, UnicodeError):
            raise CloudinaryError('Fotoğraf servisinden geçerli bir yanıt alınamadı.') from None
        if not isinstance(result, dict) or 'error' in result:
            raise CloudinaryError('Fotoğraf servisi işlemi onaylamadı.')
        return result
    except (OSError, http.client.HTTPException):
        raise CloudinaryError('Fotoğraf servisine ulaşılamadı. Daha sonra yeniden deneyebilirsin.') from None
    finally:
        connection.close()


def upload_avatar(upload, *, account_id):
    cloud, key, secret, timeout = _config()
    content, kind, mime = validate_image_file(upload)
    public_id = f'alumni/avatars/{int(account_id)}/{uuid4().hex}'
    fields = _signed_fields({
        'public_id': public_id, 'timestamp': str(int(time.time())),
        'overwrite': 'false', 'allowed_formats': 'jpg,jpeg,png,webp',
        'transformation': 'c_limit,h_512,w_512',
    }, key, secret)
    boundary = 'alumni-' + uuid4().hex
    chunks = []
    for name, value in fields.items():
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    chunks.extend([
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="avatar.{kind}"\r\nContent-Type: {mime}\r\n\r\n'.encode(),
        content, f'\r\n--{boundary}--\r\n'.encode(),
    ])
    result = _request(cloud, 'upload', b''.join(chunks), f'multipart/form-data; boundary={boundary}', timeout)
    if result.get('public_id') != public_id or result.get('resource_type') != 'image' or result.get('format') not in ('jpg', 'jpeg', 'png', 'webp'):
        raise CloudinaryError('Fotoğraf servisi beklenen görseli döndürmedi.')
    return {
        'public_id': public_id,
        'url': f'https://res.cloudinary.com/{cloud}/image/upload/c_fill,g_auto,h_160,w_160/{public_id}.{result["format"]}',
    }


def delete_avatar(public_id, *, account_id):
    if not re.fullmatch(rf'alumni/avatars/{int(account_id)}/[a-f0-9]{{32}}', public_id):
        raise CloudinaryError('Fotoğraf kaydı bu hesaba ait değil.')
    cloud, key, secret, timeout = _config()
    fields = _signed_fields({'public_id': public_id, 'timestamp': str(int(time.time())), 'invalidate': 'true'}, key, secret)
    result = _request(cloud, 'destroy', urlencode(fields).encode(), 'application/x-www-form-urlencoded', timeout)
    if result.get('result') not in ('ok', 'not found'):
        raise CloudinaryError('Fotoğraf servisi silme işlemini onaylamadı.')
