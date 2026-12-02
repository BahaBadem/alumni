"""Oturumdaki hesaba bağlı kişisel kayıtlar ve sahiplik kuralları."""

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from core.models import Announcement, Application, JobPosting, UserProfile
from core.services import application_service, job_posting_service


PROFILE_FIELDS = ('name', 'birth_date', 'city', 'school')
JOB_FIELDS = ('title', 'company_name', 'description', 'employment_type', 'location',
              'salary_range', 'contact_email', 'application_url', 'is_active', 'deadline')
ANNOUNCEMENT_FIELDS = ('title', 'content', 'author', 'category', 'is_active')


def require_active_account(user):
    """Okuma ve kendi adına başvuru için topluluk rolü aranmaz."""
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied


def roles_for(user):
    require_active_account(user)
    return frozenset(group.name for group in user.groups.all())


def require_roles(user, allowed):
    roles = roles_for(user)
    if not roles.intersection(allowed):
        raise PermissionDenied
    return roles


def profile_for(user, *, required=True):
    require_active_account(user)
    profile = UserProfile.objects.filter(auth_user_id=user.pk).first()
    if profile is None and required:
        raise PermissionDenied('Önce profil bilgilerini tamamlamalısın.')
    return profile


@transaction.atomic
def save_profile(user, data):
    roles_for(user)
    account = get_user_model().objects.select_for_update().get(pk=user.pk)
    profile = UserProfile.objects.filter(auth_user=account).first() or UserProfile(auth_user=account)
    for field in PROFILE_FIELDS:
        setattr(profile, field, data[field])
    if profile.birth_date > timezone.localdate():
        raise ValidationError({'birth_date': 'Doğum tarihi gelecekte olamaz.'})
    profile.full_clean()
    profile.save()
    account.first_name = profile.name
    account.save(update_fields=['first_name'])
    return profile


def my_application(user, application_id, *, lock=False):
    queryset = Application.objects.select_related('job', 'applicant').filter(applicant=profile_for(user))
    if lock:
        queryset = queryset.select_for_update(of=('self',))
    return get_object_or_404(queryset, pk=application_id)


@transaction.atomic
def apply_to_job(user, job_id, data):
    profile = profile_for(user)
    job = get_object_or_404(JobPosting.objects.select_for_update(), pk=job_id)
    if job.poster_id == profile.pk:
        raise ValidationError('Kendi ilanına başvuramazsın.')
    try:
        return application_service.create_application(
            job_id=job.pk, applicant_id=profile.pk, status='PENDING',
            cover_letter=data.get('cover_letter', ''), resume_url=data.get('resume_url') or None,
        )
    except application_service.ApplicationValidationError as error:
        raise ValidationError(str(error)) from error


@transaction.atomic
def update_my_application(user, application_id, data):
    application = my_application(user, application_id, lock=True)
    if application.status != 'PENDING':
        raise ValidationError('Ön yazı ve CV yalnızca beklemedeki başvurularda güncellenebilir.')
    application.cover_letter = data.get('cover_letter', '')
    application.resume_url = data.get('resume_url') or None
    try:
        application_service.validate_application_data(
            cover_letter=application.cover_letter, resume_url=application.resume_url, is_partial=True,
        )
    except application_service.ApplicationValidationError as error:
        raise ValidationError(str(error)) from error
    application.full_clean()
    application.save(update_fields=['cover_letter', 'resume_url', 'updated_at'])
    return application


@transaction.atomic
def withdraw_application(user, application_id):
    application = my_application(user, application_id, lock=True)
    if application.status not in ('PENDING', 'IN_REVIEW'):
        raise ValidationError('Bu başvuru artık geri çekilemez.')
    application.status = 'WITHDRAWN'
    application.save(update_fields=['status', 'updated_at'])
    return application


def my_job(user, job_id, *, lock=False):
    require_roles(user, {'ALUMNI'})
    queryset = JobPosting.objects.filter(poster=profile_for(user))
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset, pk=job_id)


@transaction.atomic
def save_my_job(user, data, job_id=None):
    require_roles(user, {'ALUMNI'})
    job = my_job(user, job_id, lock=True) if job_id else JobPosting(poster=profile_for(user))
    for field in JOB_FIELDS:
        setattr(job, field, data[field])
    try:
        job_posting_service.validate_job_posting_data(
            title=job.title, company_name=job.company_name, description=job.description,
            employment_type=job.employment_type, contact_email=job.contact_email,
            application_url=job.application_url, deadline=job.deadline, is_partial=bool(job_id),
        )
    except job_posting_service.JobPostingValidationError as error:
        raise ValidationError(str(error)) from error
    job.full_clean()
    job.save()
    return job


@transaction.atomic
def close_my_job(user, job_id):
    job = my_job(user, job_id, lock=True)
    job.is_active = False
    job.save(update_fields=['is_active', 'updated_at'])
    return job


@transaction.atomic
def review_application(user, job_id, application_id, status):
    job = my_job(user, job_id, lock=True)
    application = get_object_or_404(Application.objects.select_for_update(), pk=application_id, job=job)
    if application.applicant_id == job.poster_id:
        raise PermissionDenied
    if application.status not in ('PENDING', 'IN_REVIEW') or status not in ('IN_REVIEW', 'ACCEPTED', 'REJECTED'):
        raise ValidationError('Bu durum geçişine izin verilmiyor.')
    application.status = status
    application.save(update_fields=['status', 'updated_at'])
    return application


def my_announcement(user, announcement_id, *, lock=False):
    require_roles(user, {'ACADEMIC'})
    queryset = Announcement.objects.filter(author_user=profile_for(user))
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset, pk=announcement_id)


@transaction.atomic
def save_my_announcement(user, data, announcement_id=None):
    require_roles(user, {'ACADEMIC'})
    announcement = my_announcement(user, announcement_id, lock=True) if announcement_id else Announcement(author_user=profile_for(user))
    for field in ANNOUNCEMENT_FIELDS:
        setattr(announcement, field, data[field])
    announcement.full_clean()
    announcement.save()
    return announcement


@transaction.atomic
def archive_my_announcement(user, announcement_id):
    announcement = my_announcement(user, announcement_id, lock=True)
    announcement.is_active = False
    announcement.save(update_fields=['is_active'])
    return announcement
