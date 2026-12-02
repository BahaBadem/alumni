"""Portal yöneticisi rolünü ve ona ait sınırlı yönetim izinlerini yönetir."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction


ADMIN_ROLE = 'ADMIN'


def is_portal_admin(user, *, roles=None):
    return bool(
        user is not None and user.is_authenticated and user.is_active and user.is_staff
        and (user.is_superuser or (ADMIN_ROLE in roles if roles is not None else user.groups.filter(name=ADMIN_ROLE).exists()))
    )


def ensure_admin_group():
    group, _ = Group.objects.get_or_create(name=ADMIN_ROLE)
    core_permissions = Permission.objects.filter(
        content_type__app_label='core',
        content_type__model__in=('userprofile', 'announcement', 'jobposting', 'application'),
    )
    account_permissions = Permission.objects.filter(
        content_type__app_label='auth', content_type__model='user',
        codename__in=('view_user', 'add_user', 'change_user'),
    )
    group.permissions.set(core_permissions | account_permissions)
    return group


def validate_admin_retention(account, *, is_active, keep_admin=True):
    if account.pk and account.is_active and account.groups.filter(name=ADMIN_ROLE).exists():
        if not is_active or not keep_admin:
            others = get_user_model().objects.filter(
                is_active=True, is_staff=True, groups__name=ADMIN_ROLE,
            ).exclude(pk=account.pk)
            if not others.exists():
                raise ValidationError('Son aktif yöneticinin rolü kaldırılamaz veya hesabı devre dışı bırakılamaz.')


@transaction.atomic
def set_admin_role(*, account_id, actor, enabled):
    if not is_portal_admin(actor) or not actor.has_perm('auth.change_user'):
        raise PermissionDenied
    accounts = get_user_model().objects
    # Eşzamanlı rol kaldırma işlemleri mevcut yöneticiler üzerinde sıralanır.
    list(accounts.select_for_update().filter(groups__name=ADMIN_ROLE).order_by('pk'))
    account = accounts.select_for_update().get(pk=account_id)
    if account.is_superuser:
        raise ValidationError('Teknik yönetici hesapları bu işlemle değiştirilemez.')
    if enabled:
        if not account.is_active:
            raise ValidationError('Önce hesabı etkinleştirin.')
        account.groups.add(ensure_admin_group())
        account.is_staff = True
    else:
        validate_admin_retention(account, is_active=account.is_active, keep_admin=False)
        account.groups.remove(*Group.objects.filter(name=ADMIN_ROLE))
        account.is_staff = False
    account.save(update_fields=['is_staff'])
    return account


@transaction.atomic
def create_portal_admin(*, username, password, email=''):
    username = username.strip().lower()
    email = email.strip().lower()
    accounts = get_user_model().objects
    if accounts.filter(username__iexact=username).exists():
        raise ValidationError('Bu kullanıcı adı zaten kullanılıyor; mevcut hesap değiştirilmedi.')
    account = get_user_model()(username=username, email=email, first_name='Admin', is_staff=True)
    account.full_clean(exclude=['password'])
    validate_password(password, account)
    account.set_password(password)
    account.save()
    account.groups.add(ensure_admin_group())
    return account
