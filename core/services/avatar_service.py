"""Oturumdaki hesabın profil fotoğrafı ve dış servis yaşam döngüsü."""

import logging
from functools import partial

from django.db import DatabaseError, transaction

from core.models import UserProfile
from core.out_services import cloudinary_service
from core.services.user_space_service import profile_for


logger = logging.getLogger(__name__)


def _cleanup(public_id, account_id):
    try:
        cloudinary_service.delete_avatar(public_id, account_id=account_id)
    except cloudinary_service.CloudinaryError:
        logger.warning('Eski profil fotoğrafı dış servisten temizlenemedi.')


def save_avatar(user, upload):
    profile_for(user)
    # Ağ çağrısı sırasında veritabanı kilidi tutulmaz.
    asset = cloudinary_service.upload_avatar(upload, account_id=user.pk)
    try:
        with transaction.atomic():
            profile = UserProfile.objects.select_for_update().get(auth_user_id=user.pk)
            previous = profile.avatar_public_id
            profile.avatar_public_id, profile.avatar_url = asset['public_id'], asset['url']
            profile.save(update_fields=['avatar_public_id', 'avatar_url'])
            if previous:
                transaction.on_commit(partial(_cleanup, previous, user.pk))
    except DatabaseError:
        _cleanup(asset['public_id'], user.pk)
        raise
    return profile


@transaction.atomic
def remove_avatar(user):
    profile_for(user)
    profile = UserProfile.objects.select_for_update().get(auth_user_id=user.pk)
    previous = profile.avatar_public_id
    profile.avatar_url = profile.avatar_public_id = ''
    profile.save(update_fields=['avatar_url', 'avatar_public_id'])
    if previous:
        transaction.on_commit(partial(_cleanup, previous, user.pk))
    return profile
