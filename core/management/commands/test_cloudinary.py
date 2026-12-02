"""Geçici bir PNG yükleyip silerek Cloudinary bağlantısını doğrular."""

import base64

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError

from core.out_services.cloudinary_service import CloudinaryError, upload_avatar, delete_avatar


class Command(BaseCommand):
    help = 'Cloudinary bağlantısını geçici bir test görseli yükleyip silerek kontrol eder.'

    def handle(self, *args, **options):
        content = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNwaHAAAAIEAQFd/gSVAAAAAElFTkSuQmCC')
        try:
            asset = upload_avatar(SimpleUploadedFile('test.png', content, content_type='image/png'), account_id=0)
            delete_avatar(asset['public_id'], account_id=0)
        except CloudinaryError as error:
            raise CommandError(str(error)) from None
        self.stdout.write(self.style.SUCCESS('Cloudinary test görseli yüklendi ve temizlendi.'))
