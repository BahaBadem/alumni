"""Hesap ve profil kaydını birlikte oluşturur; rol taleplerini yönetir."""

from functools import partial

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from core.models import UserProfile
from core.services.notification_service import send_welcome_email


def email_in_use(email):
    return get_user_model().objects.filter(Q(username__iexact=email) | Q(email__iexact=email)).exists()


def validate_registration(*, name, email, birth_date, city, school, requested_role, password):
    """Form ve servis girişinde aynı kayıt kurallarını uygular."""
    email = email.strip().lower()
    name, city, school = name.strip(), city.strip(), school.strip()
    errors = {}
    if email_in_use(email):
        errors['email'] = ['Bu e-posta adresiyle bir hesap zaten var. Giriş yapabilirsin.']
    if birth_date > timezone.localdate():
        errors['birth_date'] = ['Doğum tarihi gelecekte olamaz.']
    if requested_role not in UserProfile.MembershipRole.values:
        errors['requested_role'] = ['Geçerli bir üyelik türü seç.']
    for key, value, minimum, maximum in (
        ('name', name, 2, 150), ('city', city, 1, 100), ('school', school, 2, 200),
    ):
        if not minimum <= len(value) <= maximum:
            errors[key] = [f'Bu alan {minimum}–{maximum} karakter arasında olmalı.']
    account = get_user_model()(username=email, email=email, first_name=name)
    try:
        account.full_clean(exclude=['password'], validate_unique=False)
    except ValidationError:
        errors.setdefault('email', ['Geçerli, en fazla 150 karakterlik bir e-posta adresi gir.'])
    try:
        validate_password(password, user=account)
    except ValidationError as error:
        errors['password1'] = error.messages
    if errors:
        raise ValidationError(errors)
    return {'name': name, 'email': email, 'city': city, 'school': school}


def register_account(*, name, email, birth_date, city, school, requested_role, password):
    values = validate_registration(
        name=name, email=email, birth_date=birth_date, city=city, school=school,
        requested_role=requested_role, password=password,
    )
    try:
        with transaction.atomic():
            account = get_user_model().objects.create_user(
                username=values['email'], email=values['email'],
                first_name=values['name'], password=password,
            )
            UserProfile.objects.create(
                auth_user=account, name=values['name'], birth_date=birth_date,
                city=values['city'], school=values['school'], requested_role=requested_role,
                membership_status=UserProfile.MembershipStatus.PENDING,
            )
            transaction.on_commit(partial(send_welcome_email, name=values['name'], email=values['email']))
    except IntegrityError:
        # Eşzamanlı iki kayıt isteğinde username tekilliği de aynı adresi korur.
        if email_in_use(values['email']):
            raise ValidationError({'email': ['Bu e-posta adresiyle bir hesap zaten var. Giriş yapabilirsin.']}) from None
        raise
    return account


@transaction.atomic
def review_membership(*, profile_id, actor, approve):
    if not actor.is_active or not actor.has_perm('core.approve_membership'):
        raise PermissionDenied
    # auth_user nullable olduğu için PostgreSQL'de yalnızca profil satırını kilitle.
    profile = UserProfile.objects.select_for_update(of=('self',)).select_related('auth_user').get(pk=profile_id)
    if profile.membership_status != UserProfile.MembershipStatus.PENDING:
        raise ValidationError('Yalnızca onay bekleyen üyelik talepleri değerlendirilebilir.')
    if not profile.auth_user_id or not profile.auth_user.is_active:
        raise ValidationError('Üyelik için aktif bir giriş hesabı gerekli.')
    if profile.requested_role not in UserProfile.MembershipRole.values:
        raise ValidationError('Geçerli bir üyelik türü gerekli.')
    if approve:
        group, _ = Group.objects.get_or_create(name=profile.requested_role)
        profile.auth_user.groups.add(group)
        profile.membership_status = UserProfile.MembershipStatus.APPROVED
    else:
        profile.membership_status = UserProfile.MembershipStatus.REJECTED
    profile.save(update_fields=['membership_status'])
    return profile
