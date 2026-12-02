"""Kişisel çalışma alanı ve üyeler için salt okunur portal sayfaları."""

from django.contrib import messages
from django.contrib.auth.views import PasswordChangeView
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from core.account_forms import AnnouncementForm, ApplicationForm, JobForm, ProfileForm, AvatarForm
from core.models import Announcement, Application, JobPosting, UserProfile
from core.services import user_space_service as space
from core.services import avatar_service
from core.out_services.cloudinary_service import CloudinaryError


def _render(request, template, **context):
    roles = space.roles_for(request.user)
    titles = {
        'account/applications.html': 'Başvurularım',
        'account/application_detail.html': 'Başvurum',
        'account/jobs.html': 'İlanlarım',
        'account/received_applications.html': 'Gelen başvurular',
        'account/announcements.html': 'Duyurularım',
    }
    context.setdefault('page_title', titles.get(template, 'Hesabım'))
    profile = context.setdefault('profile', space.profile_for(request.user, required=False))
    context.update(is_candidate=profile is not None, is_alumni='ALUMNI' in roles,
                   is_academic='ACADEMIC' in roles)
    return render(request, template, context)


def _form_error(form, error):
    if hasattr(error, 'error_dict'):
        for field, errors in error.message_dict.items():
            form.add_error(field if field in form.fields else None, errors)
    else:
        form.add_error(None, error)


def _form_page(request, form, title, back, submit_label='Değişiklikleri kaydet', **context):
    response = _render(request, 'account/form.html', form=form, page_title=title,
                       back_url=back, submit_label=submit_label, **context)
    if form.is_bound and form.errors:
        response.status_code = 400
    return response


def _page(request, queryset):
    return Paginator(queryset, 12).get_page(request.GET.get('page'))


@require_safe
def account_dashboard(request):
    roles = space.roles_for(request.user)
    profile = space.profile_for(request.user, required=False)
    applications = Application.objects.filter(applicant=profile) if profile else Application.objects.none()
    jobs = JobPosting.objects.filter(poster=profile) if profile and 'ALUMNI' in roles else JobPosting.objects.none()
    announcements = Announcement.objects.filter(author_user=profile) if profile and 'ACADEMIC' in roles else Announcement.objects.none()
    return _render(request, 'registration/account.html', profile=profile,
                   application_count=applications.count(), job_count=jobs.count(),
                   announcement_count=announcements.count(),
                   recent_applications=applications.select_related('job')[:3],
                   role_names=[label for value, label in UserProfile.MembershipRole.choices if value in roles])


@require_http_methods(['GET', 'POST'])
def profile_edit(request):
    profile = space.profile_for(request.user, required=False)
    form = ProfileForm(request.POST if request.method == 'POST' else None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        try:
            space.save_profile(request.user, form.cleaned_data)
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, 'Profil bilgilerin güncellendi.')
            return redirect('account')
    return _form_page(request, form, 'Profilim', reverse('account'), photo_form=AvatarForm())


@require_POST
def profile_photo(request):
    profile = space.profile_for(request.user)
    form = AvatarForm(request.POST, request.FILES)
    action = request.POST.get('action', 'upload')
    try:
        if action == 'remove':
            avatar_service.remove_avatar(request.user)
        elif action == 'upload' and form.is_valid():
            avatar_service.save_avatar(request.user, form.cleaned_data['avatar'])
        else:
            if not form.errors:
                form.add_error(None, 'Geçerli bir fotoğraf işlemi seç.')
            raise ValidationError('Fotoğraf güncellenemedi.')
    except (CloudinaryError, ValidationError) as error:
        form.add_error(None, str(error) if isinstance(error, CloudinaryError) else 'Fotoğraf bilgilerini kontrol et.')
        response = _form_page(request, ProfileForm(instance=profile), 'Profilim', reverse('account'), photo_form=form)
        response.status_code = 400
        return response
    messages.success(request, 'Profil fotoğrafın güncellendi.' if action == 'upload' else 'Profil fotoğrafın kaldırıldı.')
    return redirect('account_profile')


class AccountPasswordChangeView(PasswordChangeView):
    template_name = 'account/form.html'
    success_url = reverse_lazy('account_security')
    extra_context = {'page_title': 'Güvenlik', 'submit_label': 'Şifreyi güncelle', 'back_url': reverse_lazy('account')}

    def form_valid(self, form):
        messages.success(self.request, 'Şifren güncellendi. Oturumun açık kalmaya devam ediyor.')
        return super().form_valid(form)


@require_safe
def my_applications(request):
    profile = space.profile_for(request.user)
    queryset = Application.objects.filter(applicant=profile).select_related('job')
    status = request.GET.get('status', '')
    if status in dict(Application.STATUS_CHOICES):
        queryset = queryset.filter(status=status)
    return _render(request, 'account/applications.html', page_obj=_page(request, queryset),
                   status_filter=status, statuses=Application.STATUS_CHOICES)


@require_http_methods(['GET', 'POST'])
def my_application_detail(request, application_id):
    application = space.my_application(request.user, application_id)
    form = ApplicationForm(request.POST if request.method == 'POST' else None, initial={'cover_letter': application.cover_letter, 'resume_url': application.resume_url})
    if request.method == 'POST':
        try:
            if request.POST.get('action') == 'withdraw':
                space.withdraw_application(request.user, application_id)
            elif request.POST.get('action') == 'update' and form.is_valid():
                space.update_my_application(request.user, application_id, form.cleaned_data)
            else:
                if not form.errors:
                    form.add_error(None, 'Geçerli bir işlem seç.')
                raise ValidationError('Başvuru güncellenemedi.')
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, 'Başvurun güncellendi.')
            return redirect('my_application_detail', application_id=application_id)
    response = _render(request, 'account/application_detail.html', application=application, form=form)
    if form.is_bound and form.errors:
        response.status_code = 400
    return response


@require_http_methods(['GET', 'POST'])
def apply_to_job(request, job_id):
    profile = space.profile_for(request.user)
    job = get_object_or_404(_open_jobs(), pk=job_id)
    if job.poster_id == profile.pk:
        raise PermissionDenied
    existing = Application.objects.filter(job=job, applicant=profile).first()
    if existing:
        messages.info(request, 'Bu ilana ait başvurun zaten bulunuyor.')
        return redirect('my_application_detail', application_id=existing.pk)
    form = ApplicationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            application = space.apply_to_job(request.user, job_id, form.cleaned_data)
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, 'Başvurun alındı.')
            return redirect('my_application_detail', application_id=application.pk)
    return _form_page(request, form, job.title + ' için başvur', reverse('jobs_page'),
                      submit_label='Başvuruyu gönder', job=job)


@require_safe
def my_jobs(request):
    space.require_roles(request.user, {'ALUMNI'})
    queryset = JobPosting.objects.filter(poster=space.profile_for(request.user)).annotate(received_count=Count('applications'))
    return _render(request, 'account/jobs.html', page_obj=_page(request, queryset))


@require_http_methods(['GET', 'POST'])
def my_job_edit(request, job_id=None):
    space.require_roles(request.user, {'ALUMNI'})
    profile = space.profile_for(request.user)
    job = space.my_job(request.user, job_id) if job_id else None
    form = JobForm(request.POST if request.method == 'POST' else None, instance=job,
                   initial={'contact_email': request.user.email} if job is None else None)
    if request.method == 'POST' and form.is_valid():
        try:
            space.save_my_job(request.user, form.cleaned_data, job_id)
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, 'İlanın kaydedildi.')
            return redirect('my_jobs')
    return _form_page(request, form, 'İlanı düzenle' if job else 'Yeni ilan', reverse('my_jobs'),
                      submit_label='Değişiklikleri kaydet' if job else 'İlanı oluştur', profile=profile)


@require_POST
def my_job_close(request, job_id):
    space.close_my_job(request.user, job_id)
    messages.success(request, 'İlan yayından kaldırıldı. Başvurular korunuyor.')
    return redirect('my_jobs')


@require_safe
def received_applications(request, job_id):
    job = space.my_job(request.user, job_id)
    queryset = Application.objects.filter(job=job).select_related('applicant')
    return _render(request, 'account/received_applications.html', job=job, page_obj=_page(request, queryset))


@require_POST
def review_received_application(request, job_id, application_id):
    try:
        space.review_application(request.user, job_id, application_id, request.POST.get('status'))
    except ValidationError as error:
        messages.error(request, ' '.join(error.messages))
    else:
        messages.success(request, 'Başvuru durumu güncellendi.')
    return redirect('received_applications', job_id=job_id)


@require_safe
def my_announcements(request):
    space.require_roles(request.user, {'ACADEMIC'})
    queryset = Announcement.objects.filter(author_user=space.profile_for(request.user))
    return _render(request, 'account/announcements.html', page_obj=_page(request, queryset))


@require_http_methods(['GET', 'POST'])
def my_announcement_edit(request, announcement_id=None):
    space.require_roles(request.user, {'ACADEMIC'})
    profile = space.profile_for(request.user)
    announcement = space.my_announcement(request.user, announcement_id) if announcement_id else None
    form = AnnouncementForm(request.POST if request.method == 'POST' else None, instance=announcement,
                            initial={'author': profile.name[:100]} if announcement is None else None)
    if request.method == 'POST' and form.is_valid():
        try:
            space.save_my_announcement(request.user, form.cleaned_data, announcement_id)
        except ValidationError as error:
            _form_error(form, error)
        else:
            messages.success(request, 'Duyurun kaydedildi.')
            return redirect('my_announcements')
    return _form_page(request, form, 'Duyuruyu düzenle' if announcement else 'Yeni duyuru', reverse('my_announcements'),
                      submit_label='Değişiklikleri kaydet' if announcement else 'Duyuruyu oluştur')


@require_POST
def my_announcement_archive(request, announcement_id):
    space.archive_my_announcement(request.user, announcement_id)
    messages.success(request, 'Duyuru yayından kaldırıldı.')
    return redirect('my_announcements')


def _open_jobs():
    return JobPosting.objects.filter(is_active=True).filter(Q(deadline__isnull=True) | Q(deadline__gte=timezone.localdate()))


def portal_directory(request, user_id=None):
    space.require_active_account(request.user)
    queryset = UserProfile.objects.filter(Q(auth_user__isnull=True) | Q(auth_user__is_active=True, auth_user__groups__name='ALUMNI')).distinct()
    if user_id:
        queryset = queryset.filter(pk=get_object_or_404(queryset, pk=user_id).pk)
    query = request.GET.get('q', '').strip()[:100]
    if query:
        queryset = queryset.filter(Q(name__icontains=query) | Q(school__icontains=query) | Q(city__icontains=query))
    return _render(request, 'portal/directory.html', page_obj=_page(request, queryset), query=query)


def portal_jobs(request, job_id=None, user_id=None):
    space.require_active_account(request.user)
    if user_id is not None:
        if user_id != space.profile_for(request.user).pk:
            raise Http404
        if job_id:
            space.my_job(request.user, job_id)
            return redirect('my_job_edit', job_id=job_id)
        space.require_roles(request.user, {'ALUMNI'})
        return redirect('my_jobs')
    if job_id:
        job = get_object_or_404(_open_jobs(), pk=job_id)
        profile = space.profile_for(request.user, required=False)
        existing = Application.objects.filter(job=job, applicant=profile).first() if profile else None
        return _render(request, 'portal/job_detail.html', job=job, existing_application=existing,
                       can_apply=bool(profile and job.poster_id != profile.pk))
    queryset = _open_jobs()
    query = request.GET.get('q', '').strip()[:100]
    if query:
        queryset = queryset.filter(Q(title__icontains=query) | Q(company_name__icontains=query) | Q(location__icontains=query))
    return _render(request, 'portal/jobs.html', page_obj=_page(request, queryset), query=query)


def portal_announcements(request, announcement_id=None):
    space.require_active_account(request.user)
    queryset = Announcement.objects.filter(is_active=True)
    if announcement_id:
        return _render(request, 'portal/announcement_detail.html', announcement=get_object_or_404(queryset, pk=announcement_id))
    return _render(request, 'portal/announcements.html', page_obj=_page(request, queryset))


def portal_applications(request, application_id=None, job_id=None, user_id=None):
    profile = space.profile_for(request.user)
    if user_id is not None and user_id != profile.pk:
        raise Http404
    if job_id:
        space.my_job(request.user, job_id)
        if application_id:
            get_object_or_404(Application, pk=application_id, job_id=job_id)
        return redirect('received_applications', job_id=job_id)
    if application_id:
        application = space.my_application(request.user, application_id)
        return redirect('my_application_detail', application_id=application.pk)
    return redirect('my_applications')


def permission_denied(request, exception=None):
    return render(request, '403.html', status=403)
