"""Kişisel sayfalarda gerçek oturum, rol ve kayıt sahipliği testleri."""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group
from django.core.exceptions import PermissionDenied
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Announcement, Application, JobPosting, UserProfile
from core.services.admin_service import ensure_admin_group
from core.services import user_space_service as space


class UserSpaceTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        def member(name, role):
            account = get_user_model().objects.create_user(username=name, email=name + '@example.com')
            if role:
                account.groups.add(Group.objects.get_or_create(name=role)[0])
            profile = UserProfile.objects.create(
                auth_user=account, name=name.title() + ' Üye', birth_date=date(2003, 4, 12),
                city='İstanbul', school='Test Üniversitesi', requested_role=role or 'STUDENT',
                membership_status='APPROVED' if role else 'PENDING',
            )
            return account, profile
        cls.student, cls.student_profile = member('student', 'STUDENT')
        cls.other, cls.other_profile = member('other', 'STUDENT')
        cls.alumni, cls.alumni_profile = member('alumni', 'ALUMNI')
        cls.academic, cls.academic_profile = member('academic', 'ACADEMIC')
        cls.pending, cls.pending_profile = member('pending', '')
        cls.job = JobPosting.objects.create(
            poster=cls.alumni_profile, title='Yazılım Stajı', company_name='Örnek Şirket',
            description='Yazılım ekibimize yeni bir ekip arkadaşı arıyoruz.', contact_email='hr@example.com',
        )
        cls.other_job = JobPosting.objects.create(
            poster=cls.other_profile, title='Başka Pozisyon', company_name='Diğer Şirket', contact_email='other-hr@example.com',
        )
        cls.application = Application.objects.create(
            job=cls.job, applicant=cls.student_profile, cover_letter='Kendi özel ön yazım', resume_url='https://example.com/student-cv.pdf',
        )
        cls.other_application = Application.objects.create(
            job=cls.other_job, applicant=cls.other_profile, cover_letter='Gizli başvuru içeriği', resume_url='https://example.com/private-cv.pdf',
        )
        cls.announcement = Announcement.objects.create(
            author_user=cls.academic_profile, title='Kariyer Etkinliği', content='Kampüste kariyer buluşması düzenleniyor.', author='Kariyer Birimi',
        )

    def login(self, account=None):
        self.client.force_login(account or self.student)

    def url(self, name, *args):
        return reverse(name, args=args or None)

    def job_payload(self, **overrides):
        return {
            'title': 'Backend Geliştirici', 'company_name': 'Örnek Yazılım',
            'description': 'Python ve Django uygulamaları geliştirilecek.', 'employment_type': 'REMOTE',
            'location': 'İstanbul', 'salary_range': '', 'contact_email': 'hiring@example.com',
            'application_url': '', 'is_active': 'on', 'deadline': '', **overrides,
        }

    def profile_payload(self, **overrides):
        return {'name': 'Güncel Üye', 'birth_date': '2003-04-12', 'city': 'Ankara', 'school': 'Yeni Üniversite', **overrides}

    def test_pending_user_has_basic_pages_but_no_publication_pages(self):
        self.login(self.pending)
        for route in ('account', 'account_profile', 'account_security', 'my_applications', 'users_page', 'announcements_page', 'jobs_page'):
            self.assertEqual(self.client.get(self.url(route)).status_code, 200)
        for route in ('my_jobs', 'my_job_create', 'my_announcements', 'my_announcement_create'):
            self.assertEqual(self.client.get(self.url(route)).status_code, 403)
        self.assertContains(self.client.get(self.url('account')), 'Onay bekliyor')

    def test_profile_can_only_update_safe_fields_on_own_account(self):
        self.login()
        response = self.client.post(self.url('account_profile'), self.profile_payload(
            auth_user=self.other.pk, user_id=self.other_profile.pk, requested_role='ADMIN',
            membership_status='APPROVED', is_staff='1', email='changed@example.com',
        ))
        self.assertRedirects(response, self.url('account'))
        self.student_profile.refresh_from_db()
        self.student.refresh_from_db()
        self.other_profile.refresh_from_db()
        self.assertEqual(self.student_profile.name, 'Güncel Üye')
        self.assertEqual(self.student.first_name, 'Güncel Üye')
        self.assertEqual(self.student.email, 'student@example.com')
        self.assertEqual(self.student_profile.auth_user_id, self.student.pk)
        self.assertEqual(self.student_profile.requested_role, 'STUDENT')
        self.assertFalse(self.student.is_staff)
        self.assertEqual(list(self.student.groups.values_list('name', flat=True)), ['STUDENT'])
        self.assertEqual(self.other_profile.city, 'İstanbul')

    def test_profile_invalid_or_empty_submission_preserves_saved_values(self):
        self.login()
        for payload in ({}, self.profile_payload(birth_date=str(timezone.localdate() + timedelta(days=1)))):
            self.assertEqual(self.client.post(self.url('account_profile'), payload).status_code, 400)
        self.student_profile.refresh_from_db()
        self.assertEqual(self.student_profile.city, 'İstanbul')

    def test_missing_profile_is_created_for_session_without_claiming_an_existing_record(self):
        account = get_user_model().objects.create_user(username='new-account')
        self.login(account)
        self.assertEqual(self.client.get(self.url('account')).status_code, 200)
        response = self.client.post(self.url('account_profile'), self.profile_payload(id=self.other_profile.pk, auth_user=self.other.pk))
        self.assertRedirects(response, self.url('account'))
        profile = UserProfile.objects.get(auth_user=account)
        self.assertNotEqual(profile.pk, self.other_profile.pk)
        self.assertEqual(profile.membership_status, 'NONE')
        self.assertFalse(account.groups.exists())

    def test_dashboard_statistics_and_recent_records_are_personal(self):
        self.login()
        response = self.client.get(self.url('account'))
        self.assertEqual(response.context['application_count'], 1)
        self.assertEqual(list(response.context['recent_applications']), [self.application])
        self.assertEqual(response.context['job_count'], 0)
        self.assertNotContains(response, 'Gizli başvuru içeriği')

    def test_candidate_list_and_detail_never_expose_other_applications(self):
        self.login()
        response = self.client.get(self.url('my_applications'))
        self.assertContains(response, '<title>Başvurularım | Alumni Portal</title>', html=True)
        self.assertEqual(list(response.context['page_obj']), [self.application])
        self.assertNotContains(response, 'private-cv.pdf')
        self.assertEqual(self.client.get(self.url('my_application_detail', self.other_application.pk)).status_code, 404)
        self.assertEqual(self.client.post(self.url('my_application_detail', self.other_application.pk), {'action': 'withdraw'}).status_code, 404)
        self.assertEqual(self.client.get(self.url('my_applications') + '?status=ACCEPTED').context['page_obj'].paginator.count, 0)

    def test_application_create_uses_actor_and_pending_status(self):
        self.login()
        response = self.client.post(self.url('apply_to_job', self.other_job.pk), {
            'cover_letter': 'Merhaba, başvurmak istiyorum.', 'resume_url': 'https://example.com/my-cv.pdf',
            'applicant_id': self.other_profile.pk, 'job_id': self.job.pk, 'status': 'ACCEPTED',
        })
        application = Application.objects.get(job=self.other_job, applicant=self.student_profile)
        self.assertRedirects(response, self.url('my_application_detail', application.pk))
        self.assertEqual(application.status, 'PENDING')
        self.assertEqual(application.resume_url, 'https://example.com/my-cv.pdf')

    def test_duplicate_application_does_not_create_even_after_withdrawal(self):
        self.login()
        self.application.status = 'WITHDRAWN'
        self.application.save()
        response = self.client.post(self.url('apply_to_job', self.job.pk), {'cover_letter': 'Tekrar'})
        self.assertRedirects(response, self.url('my_application_detail', self.application.pk))
        self.assertEqual(Application.objects.filter(job=self.job, applicant=self.student_profile).count(), 1)

    def test_closed_expired_and_self_jobs_cannot_receive_applications(self):
        self.login()
        for field, value in (('is_active', False), ('deadline', timezone.localdate() - timedelta(days=1))):
            job = JobPosting.objects.create(title='Kapalı İlan', company_name='Şirket', contact_email='test@example.com', **{field: value})
            self.assertEqual(self.client.post(self.url('apply_to_job', job.pk), {}).status_code, 404)
        self.login(self.alumni)
        self.assertEqual(self.client.post(self.url('apply_to_job', self.job.pk), {}).status_code, 403)
        self.assertEqual(Application.objects.count(), 2)

    def test_application_rejects_invalid_cv_and_overlong_cover(self):
        self.login()
        for payload in ({'resume_url': 'javascript:alert(1)'}, {'resume_url': 'ftp://example.com/cv'}, {'cover_letter': 'x' * 3001}):
            self.assertEqual(self.client.post(self.url('apply_to_job', self.other_job.pk), payload).status_code, 400)
        self.assertFalse(Application.objects.filter(job=self.other_job, applicant=self.student_profile).exists())

    def test_pending_application_updates_only_cv_and_cover(self):
        self.login()
        response = self.client.post(self.url('my_application_detail', self.application.pk), {
            'action': 'update', 'cover_letter': 'Güncel ön yazı', 'resume_url': 'https://example.com/new.pdf',
            'status': 'ACCEPTED', 'applicant_id': self.other_profile.pk, 'job_id': self.other_job.pk,
        })
        self.assertRedirects(response, self.url('my_application_detail', self.application.pk))
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, 'PENDING')
        self.assertEqual(self.application.applicant_id, self.student_profile.pk)
        self.assertEqual(self.application.job_id, self.job.pk)
        self.assertEqual(self.application.cover_letter, 'Güncel ön yazı')

    def test_withdraw_pending_and_reviewing_but_preserve_record(self):
        self.login()
        for status in ('PENDING', 'IN_REVIEW'):
            Application.objects.filter(pk=self.application.pk).update(status=status)
            self.assertEqual(self.client.post(self.url('my_application_detail', self.application.pk), {'action': 'withdraw'}).status_code, 302)
            self.application.refresh_from_db()
            self.assertEqual(self.application.status, 'WITHDRAWN')

    def test_final_application_status_blocks_edit_and_withdraw(self):
        self.login()
        for status in ('ACCEPTED', 'REJECTED', 'WITHDRAWN'):
            Application.objects.filter(pk=self.application.pk).update(status=status)
            for action in ('update', 'withdraw'):
                response = self.client.post(self.url('my_application_detail', self.application.pk), {'action': action, 'cover_letter': 'Değiştir'})
                self.assertEqual(response.status_code, 400)
                self.application.refresh_from_db()
                self.assertEqual(self.application.status, status)
                self.assertEqual(self.application.cover_letter, 'Kendi özel ön yazım')

    def test_closed_job_does_not_prevent_withdrawing_existing_application(self):
        self.login()
        JobPosting.objects.filter(pk=self.job.pk).update(is_active=False)
        self.assertEqual(self.client.post(self.url('my_application_detail', self.application.pk), {'action': 'withdraw'}).status_code, 302)

    def test_alumni_job_create_forces_ownership(self):
        self.login(self.alumni)
        response = self.client.post(self.url('my_job_create'), self.job_payload(poster=self.other_profile.pk, poster_id=self.other_profile.pk))
        self.assertRedirects(response, self.url('my_jobs'))
        job = JobPosting.objects.get(title='Backend Geliştirici')
        self.assertEqual(job.poster_id, self.alumni_profile.pk)
        self.assertEqual(job.employment_type, 'REMOTE')

    def test_job_list_and_editor_only_own_records_and_saved_contact(self):
        self.login(self.alumni)
        response = self.client.get(self.url('my_jobs'))
        self.assertContains(response, '<title>İlanlarım | Alumni Portal</title>', html=True)
        self.assertEqual(list(response.context['page_obj']), [self.job])
        editor = self.client.get(self.url('my_job_edit', self.job.pk))
        self.assertEqual(editor.context['form']['contact_email'].value(), 'hr@example.com')
        for method in ('get', 'post'):
            self.assertEqual(getattr(self.client, method)(self.url('my_job_edit', self.other_job.pk), self.job_payload()).status_code, 404)
        self.assertEqual(self.client.post(self.url('my_job_close', self.other_job.pk)).status_code, 404)

    def test_job_edit_updates_fields_without_transferring_owner(self):
        self.login(self.alumni)
        self.assertEqual(self.client.post(self.url('my_job_edit', self.job.pk), self.job_payload(poster_id=self.other_profile.pk)).status_code, 302)
        self.job.refresh_from_db()
        self.assertEqual(self.job.title, 'Backend Geliştirici')
        self.assertEqual(self.job.poster_id, self.alumni_profile.pk)

    def test_job_close_requires_post_and_keeps_received_applications(self):
        self.login(self.alumni)
        self.assertEqual(self.client.get(self.url('my_job_close', self.job.pk)).status_code, 405)
        self.assertEqual(self.client.post(self.url('my_job_close', self.job.pk)).status_code, 302)
        self.job.refresh_from_db()
        self.assertFalse(self.job.is_active)
        self.assertTrue(Application.objects.filter(pk=self.application.pk).exists())

    def test_job_validation_preserves_state(self):
        self.login(self.alumni)
        for payload in ({}, self.job_payload(title='x'), self.job_payload(deadline=str(timezone.localdate() - timedelta(days=1))), self.job_payload(application_url='ftp://example.com/job')):
            self.assertEqual(self.client.post(self.url('my_job_create'), payload).status_code, 400)
        self.assertEqual(JobPosting.objects.count(), 2)

    def test_received_applications_are_only_visible_to_job_owner(self):
        self.login(self.alumni)
        response = self.client.get(self.url('received_applications', self.job.pk))
        self.assertContains(response, 'student-cv.pdf')
        self.assertNotContains(response, 'private-cv.pdf')
        self.assertEqual(self.client.get(self.url('received_applications', self.other_job.pk)).status_code, 404)
        self.login()
        self.assertEqual(self.client.get(self.url('received_applications', self.job.pk)).status_code, 403)

    def test_job_owner_review_changes_status_but_not_candidate_documents(self):
        self.login(self.alumni)
        url = self.url('review_received_application', self.job.pk, self.application.pk)
        self.assertEqual(self.client.get(url).status_code, 405)
        for status in ('IN_REVIEW', 'ACCEPTED'):
            self.assertEqual(self.client.post(url, {'status': status, 'cover_letter': 'İzinsiz değişiklik'}).status_code, 302)
            self.application.refresh_from_db()
            self.assertEqual(self.application.status, status)
            self.assertEqual(self.application.cover_letter, 'Kendi özel ön yazım')
        response = self.client.post(url, {'status': 'REJECTED'}, follow=True)
        self.assertContains(response, 'Bu durum geçişine izin verilmiyor.')
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, 'ACCEPTED')

    def test_review_rejects_foreign_job_or_application_pair_and_withdrawn_status(self):
        self.login(self.alumni)
        for job, application in ((self.other_job, self.other_application), (self.job, self.other_application)):
            self.assertEqual(self.client.post(self.url('review_received_application', job.pk, application.pk), {'status': 'ACCEPTED'}).status_code, 404)
        Application.objects.filter(pk=self.application.pk).update(status='WITHDRAWN')
        self.client.post(self.url('review_received_application', self.job.pk, self.application.pk), {'status': 'ACCEPTED'})
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, 'WITHDRAWN')

    def test_academic_creates_owned_announcement_and_can_archive(self):
        self.login(self.academic)
        response = self.client.post(self.url('my_announcement_create'), {
            'title': 'Yeni Duyuru', 'content': 'Yeni bir etkinlik düzenliyoruz.', 'author': 'Fakülte', 'category': 'Etkinlik',
            'is_active': 'on', 'author_user': self.other_profile.pk,
        })
        self.assertRedirects(response, self.url('my_announcements'))
        announcement = Announcement.objects.get(title='Yeni Duyuru')
        self.assertEqual(announcement.author_user_id, self.academic_profile.pk)
        self.assertEqual(self.client.get(self.url('my_announcement_archive', announcement.pk)).status_code, 405)
        self.assertEqual(self.client.post(self.url('my_announcement_archive', announcement.pk)).status_code, 302)
        announcement.refresh_from_db()
        self.assertFalse(announcement.is_active)

    def test_announcement_ownership_is_not_inferred_from_author_text(self):
        self.login(self.academic)
        legacy = Announcement.objects.create(title='Eski Duyuru', content='Eski kayıt.', author=self.academic_profile.name)
        other = Announcement.objects.create(author_user=self.other_profile, title='Başkasının Duyurusu', content='Özel taslak.', is_active=False)
        response = self.client.get(self.url('my_announcements'))
        self.assertEqual(list(response.context['page_obj']), [self.announcement])
        for announcement in (legacy, other):
            self.assertEqual(self.client.get(self.url('my_announcement_edit', announcement.pk)).status_code, 404)
            self.assertEqual(self.client.post(self.url('my_announcement_archive', announcement.pk)).status_code, 404)
        editor = self.client.get(self.url('my_announcement_edit', self.announcement.pk))
        self.assertEqual(editor.context['form']['author'].value(), 'Kariyer Birimi')

    def test_announcement_edit_and_validation(self):
        self.login(self.academic)
        url = self.url('my_announcement_edit', self.announcement.pk)
        self.assertEqual(self.client.post(url, {}).status_code, 400)
        response = self.client.post(url, {'title': 'Güncel Duyuru', 'content': 'Güncel etkinlik bilgisi.', 'author': 'Fakülte', 'category': 'Genel', 'is_active': 'on', 'author_user_id': self.other_profile.pk})
        self.assertEqual(response.status_code, 302)
        self.announcement.refresh_from_db()
        self.assertEqual(self.announcement.title, 'Güncel Duyuru')
        self.assertEqual(self.announcement.author_user_id, self.academic_profile.pk)

    def test_role_specific_pages_require_actual_groups(self):
        for account, routes in ((self.student, ('my_jobs', 'my_job_create', 'my_announcements', 'my_announcement_create')), (self.academic, ('my_jobs',))):
            self.login(account)
            for route in routes:
                self.assertEqual(self.client.get(self.url(route)).status_code, 403)
        self.login()
        self.student.groups.clear()
        self.assertEqual(self.client.get(self.url('my_applications')).status_code, 200)
        self.assertEqual(self.client.get(self.url('my_jobs')).status_code, 403)

    def test_legacy_paths_redirect_own_records_and_reject_other_user_ids(self):
        self.login()
        self.assertRedirects(self.client.get('/applications/'), self.url('my_applications'))
        self.assertRedirects(self.client.get(f'/applications/{self.application.pk}/'), self.url('my_application_detail', self.application.pk))
        self.assertRedirects(self.client.get(f'/users/{self.student_profile.pk}/applications/'), self.url('my_applications'))
        self.assertEqual(self.client.get(f'/users/{self.other_profile.pk}/applications/').status_code, 404)
        self.assertEqual(self.client.get(f'/applications/{self.other_application.pk}/').status_code, 404)
        self.login(self.alumni)
        self.assertRedirects(self.client.get(f'/users/{self.alumni_profile.pk}/jobs/'), self.url('my_jobs'))
        self.assertRedirects(self.client.get(f'/users/{self.alumni_profile.pk}/jobs/{self.job.pk}/'), self.url('my_job_edit', self.job.pk))
        self.assertEqual(self.client.get(f'/users/{self.other_profile.pk}/jobs/').status_code, 404)

    def test_member_portal_only_displays_published_jobs_and_announcements(self):
        self.login()
        hidden_job = JobPosting.objects.create(title='Gizli Taslak İlan', company_name='Şirket', contact_email='x@example.com', is_active=False)
        expired = JobPosting.objects.create(title='Süresi Dolmuş İlan', company_name='Şirket', contact_email='x@example.com', deadline=timezone.localdate() - timedelta(days=1))
        hidden_announcement = Announcement.objects.create(title='Taslak Duyuru', content='Gizli taslak.', is_active=False)
        self.assertEqual(self.client.get(self.url('jobs_page')).context['page_obj'].paginator.count, 2)
        for job in (hidden_job, expired):
            self.assertEqual(self.client.get(f'/jobs/{job.pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'/announcements/{hidden_announcement.pk}/').status_code, 404)
        self.assertNotContains(self.client.get(self.url('announcements_page')), 'Taslak Duyuru')
        self.assertEqual(self.client.get(f'/jobs/{self.job.pk}/').status_code, 200)
        self.assertEqual(self.client.get(f'/announcements/{self.announcement.pk}/').status_code, 200)

    def test_directory_displays_alumni_without_private_fields_or_management_forms(self):
        self.login()
        response = self.client.get('/users/')
        self.assertContains(response, self.alumni_profile.name)
        self.assertNotContains(response, self.other_profile.name)
        self.assertNotContains(response, 'alumni@example.com')
        self.assertNotContains(response, '2003-04-12')
        self.assertNotContains(response, 'name="birth_date"')
        self.assertEqual(self.client.get(f'/users/{self.other_profile.pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'/users/{self.alumni_profile.pk}/').status_code, 200)

    def test_member_cannot_use_legacy_web_writes_or_management_apis(self):
        self.login()
        for route in ('/users/', '/users/create/', f'/users/{self.other_profile.pk}/delete/', '/jobs/', '/announcements/create/', f'/applications/{self.application.pk}/'):
            self.assertEqual(self.client.post(route, {'action': 'STATUS', 'status': 'ACCEPTED'}).status_code, 403)
        for route in ('/api/users/', '/api/users/list/', f'/api/users/{self.student_profile.pk}/detail/', '/api/jobs', '/api/jobs/create/', '/api/announcements/', '/api/applications/', f'/api/users/{self.student_profile.pk}/applications/'):
            for method in ('get', 'post'):
                response = getattr(self.client, method)(route)
                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()['status'], 'error')
                self.assertIn('no-store', response.headers['Cache-Control'])
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, 'PENDING')

    def test_admin_keeps_management_but_needs_a_profile_for_personal_applications(self):
        admin = get_user_model().objects.create_user(username='manager', is_staff=True)
        admin.groups.add(ensure_admin_group())
        self.login(admin)
        for route in ('/admin/', '/users/', '/jobs/', '/applications/', '/api/users/', '/account/', '/account/profile/'):
            self.assertEqual(self.client.get(route).status_code, 200)
        self.assertEqual(self.client.get(self.url('my_applications')).status_code, 403)

    def test_personal_writes_require_csrf_tokens(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        client.get(self.url('account_profile'))
        for route in (self.url('account_profile'), self.url('my_application_detail', self.application.pk), self.url('apply_to_job', self.other_job.pk)):
            self.assertEqual(client.post(route, self.profile_payload()).status_code, 403)
        token = client.cookies['csrftoken'].value
        self.assertEqual(client.post(self.url('account_profile'), self.profile_payload(), HTTP_X_CSRFTOKEN=token).status_code, 302)
        client.force_login(self.alumni)
        for route in (self.url('my_job_create'), self.url('my_job_close', self.job.pk), self.url('review_received_application', self.job.pk, self.application.pk)):
            self.assertEqual(client.post(route, self.job_payload()).status_code, 403)
        client.force_login(self.academic)
        self.assertEqual(client.post(self.url('my_announcement_archive', self.announcement.pk)).status_code, 403)

    def test_password_change_checks_old_password_and_keeps_session(self):
        self.student.set_password('Eski!Parola-52398')
        self.student.save(update_fields=['password'])
        self.login()
        url = self.url('account_security')
        payload = {'old_password': 'yanlis', 'new_password1': 'Yeni!Parola-92538', 'new_password2': 'Yeni!Parola-92538'}
        invalid = self.client.post(url, payload)
        self.assertTrue(invalid.context['form'].errors)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password('Eski!Parola-52398'))
        response = self.client.post(url, {**payload, 'old_password': 'Eski!Parola-52398'})
        self.assertRedirects(response, url)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password('Yeni!Parola-92538'))
        self.assertEqual(int(self.client.session['_auth_user_id']), self.student.pk)
        self.assertContains(self.client.get(self.url('account')), 'student@example.com')

    def test_newly_registered_account_can_browse_and_apply_before_approval(self):
        response = self.client.post(self.url('register'), {
            'name': 'Yeni Kullanıcı', 'email': 'new-member@example.com', 'birth_date': '2004-05-14',
            'city': 'İstanbul', 'school': 'İstanbul Üniversitesi', 'requested_role': 'STUDENT',
            'password1': 'Oturum!Guvenli-76284', 'password2': 'Oturum!Guvenli-76284',
        })
        self.assertRedirects(response, self.url('account'))
        account = get_user_model().objects.get(username='new-member@example.com')
        for route in ('users_page', 'announcements_page', 'jobs_page', 'my_applications'):
            self.assertEqual(self.client.get(self.url(route)).status_code, 200)
        home = self.client.get('/')
        self.assertTrue({'users', 'announcements', 'jobs', 'applications'}.issubset({item['key'] for item in home.context['navigation_items']}))
        detail = self.client.get(f'/jobs/{self.job.pk}/')
        self.assertContains(detail, self.url('apply_to_job', self.job.pk))
        response = self.client.post(self.url('apply_to_job', self.job.pk), {'cover_letter': 'Staj programınıza katılmak istiyorum.'})
        application = Application.objects.get(applicant=account.portal_profile, job=self.job)
        self.assertRedirects(response, self.url('my_application_detail', application.pk))
        self.assertFalse(account.groups.exists())
        self.assertFalse(account.is_staff)
        self.assertEqual(account.portal_profile.membership_status, 'PENDING')
        self.assertEqual(application.status, 'PENDING')

    def test_pending_account_can_read_safe_route_aliases_without_private_data(self):
        self.login(self.pending)
        routes = (
            '/users', '/users/', '/users/list/', f'/users/{self.alumni_profile.pk}/',
            '/announcements', '/announcements/', '/announcements/list/', f'/announcements/{self.announcement.pk}/',
            '/jobs', '/jobs/', '/jobs/list/', f'/jobs/{self.job.pk}/',
        )
        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                for private in ('student-cv.pdf', 'private-cv.pdf', 'Gizli başvuru içeriği', 'name="birth_date"', 'alumni@example.com'):
                    self.assertNotContains(response, private)
                self.assertIn('no-store', response.headers['Cache-Control'])
        self.assertNotContains(self.client.get('/jobs/'), '/account/jobs/create/')
        self.assertNotContains(self.client.get('/announcements/'), '/account/announcements/create/')
        JobPosting.objects.filter(pk=self.job.pk).update(is_active=False)
        Announcement.objects.filter(pk=self.announcement.pk).update(is_active=False)
        self.assertEqual(self.client.get(f'/jobs/{self.job.pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'/announcements/{self.announcement.pk}/').status_code, 404)

    def test_active_accounts_can_apply_independently_of_membership_status_or_group(self):
        for account, profile in ((self.pending, self.pending_profile), (self.academic, self.academic_profile)):
            self.login(account)
            for status in ('PENDING', 'APPROVED', 'REJECTED', 'NONE'):
                UserProfile.objects.filter(pk=profile.pk).update(membership_status=status)
                job = JobPosting.objects.create(title='Yeni Staj İlanı', company_name='Test Şirketi', contact_email='hr@example.com')
                response = self.client.post(self.url('apply_to_job', job.pk), {})
                application = Application.objects.get(job=job, applicant=profile)
                self.assertRedirects(response, self.url('my_application_detail', application.pk))
                self.assertEqual(application.status, 'PENDING')
        self.assertFalse(self.pending.groups.exists())
        self.assertEqual(list(self.academic.groups.values_list('name', flat=True)), ['ACADEMIC'])

    def test_pending_account_application_lifecycle_only_changes_its_own_record(self):
        self.login(self.pending)
        response = self.client.post(self.url('apply_to_job', self.job.pk), {
            'cover_letter': 'Ön yazım', 'resume_url': 'https://example.com/pending.pdf',
            'applicant_id': self.other_profile.pk, 'status': 'ACCEPTED', 'is_staff': '1', 'requested_role': 'ADMIN',
        })
        application = Application.objects.get(job=self.job, applicant=self.pending_profile)
        self.assertRedirects(response, self.url('my_application_detail', application.pk))
        self.assertEqual(application.status, 'PENDING')
        self.assertEqual(list(self.client.get(self.url('my_applications')).context['page_obj']), [application])
        self.assertEqual(self.client.get(self.url('account')).context['application_count'], 1)
        self.assertRedirects(self.client.get('/applications/'), self.url('my_applications'))
        self.assertEqual(self.client.get(f'/applications/{self.application.pk}/').status_code, 404)
        self.assertEqual(self.client.post(self.url('my_application_detail', self.application.pk), {'action': 'withdraw'}).status_code, 404)
        self.client.post(self.url('my_application_detail', application.pk), {'action': 'update', 'cover_letter': 'Güncel kendi ön yazım', 'status': 'ACCEPTED'})
        application.refresh_from_db()
        self.assertEqual(application.status, 'PENDING')
        self.assertEqual(application.cover_letter, 'Güncel kendi ön yazım')
        self.client.post(self.url('my_application_detail', application.pk), {'action': 'withdraw'})
        application.refresh_from_db()
        self.assertEqual(application.status, 'WITHDRAWN')
        self.assertRedirects(self.client.post(self.url('apply_to_job', self.job.pk), {}), self.url('my_application_detail', application.pk))
        self.assertEqual(Application.objects.filter(job=self.job, applicant=self.pending_profile).count(), 1)
        self.assertFalse(self.pending.groups.exists())

    def test_account_without_profile_can_browse_then_complete_profile_and_apply(self):
        account = get_user_model().objects.create_user(username='no-profile')
        self.login(account)
        for route in ('users_page', 'announcements_page', 'jobs_page'):
            self.assertEqual(self.client.get(self.url(route)).status_code, 200)
        detail = self.client.get(f'/jobs/{self.job.pk}/')
        self.assertContains(detail, 'Başvurmak için profilini tamamla')
        self.assertNotContains(detail, self.url('apply_to_job', self.job.pk))
        self.assertEqual(self.client.post(self.url('apply_to_job', self.job.pk), {'applicant_id': self.other_profile.pk}).status_code, 403)
        self.assertEqual(self.client.post(self.url('account_profile'), self.profile_payload()).status_code, 302)
        self.assertEqual(self.client.post(self.url('apply_to_job', self.job.pk), {}).status_code, 302)
        self.assertTrue(Application.objects.filter(job=self.job, applicant__auth_user=account).exists())
        self.assertFalse(account.groups.exists())

    def test_basic_access_does_not_grant_pending_accounts_publication_or_management_rights(self):
        self.login(self.pending)
        for route in (
            self.url('my_job_create'), self.url('my_job_edit', self.job.pk), self.url('my_job_close', self.job.pk),
            self.url('review_received_application', self.job.pk, self.application.pk),
            self.url('my_announcement_create'), self.url('my_announcement_edit', self.announcement.pk),
            self.url('my_announcement_archive', self.announcement.pk),
            '/users/create/', f'/users/{self.other_profile.pk}/delete/', '/jobs/', '/announcements/',
        ):
            response = self.client.post(route, {**self.job_payload(), 'status': 'ACCEPTED', 'action': 'STATUS', 'author_user_id': self.pending_profile.pk})
            self.assertEqual(response.status_code, 403)
        for route in ('/api/users/', '/api/jobs/', '/api/announcements/', '/api/applications/'):
            for method in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
                response = self.client.generic(method, route, data='{}', content_type='application/json')
                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()['status'], 'error')
        self.assertEqual(self.client.get(self.url('received_applications', self.job.pk)).status_code, 403)
        self.application.refresh_from_db()
        self.job.refresh_from_db()
        self.announcement.refresh_from_db()
        self.assertEqual(self.application.status, 'PENDING')
        self.assertTrue(self.job.is_active)
        self.assertTrue(self.announcement.is_active)
        self.assertEqual((JobPosting.objects.count(), Announcement.objects.count()), (2, 1))

    def test_pending_account_application_post_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.pending)
        url = self.url('apply_to_job', self.job.pk)
        self.assertEqual(client.get(url).status_code, 200)
        self.assertEqual(client.post(url, {}).status_code, 403)
        self.assertFalse(Application.objects.filter(applicant=self.pending_profile).exists())
        response = client.post(url, {'cover_letter': 'Kendi başvurum'}, HTTP_X_CSRFTOKEN=client.cookies['csrftoken'].value)
        self.assertEqual(response.status_code, 302)
        application = Application.objects.get(applicant=self.pending_profile)
        self.assertEqual(client.post(self.url('my_application_detail', application.pk), {'action': 'withdraw'}).status_code, 403)
        application.refresh_from_db()
        self.assertEqual(application.status, 'PENDING')

    def test_application_service_still_requires_an_active_authenticated_actor(self):
        self.pending.is_active = False
        self.pending.save(update_fields=['is_active'])
        for actor in (AnonymousUser(), self.pending):
            with self.assertRaises(PermissionDenied):
                space.apply_to_job(actor, self.job.pk, {})
            with self.assertRaises(PermissionDenied):
                space.my_application(actor, self.application.pk)
        self.assertFalse(Application.objects.filter(applicant=self.pending_profile).exists())
