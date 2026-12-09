from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import UserProfile
from core.services.registration_service import register_account, review_membership
from core.services.admin_service import ensure_admin_group


class RegistrationTestCase(TestCase):
    def setUp(self):
        self.payload = {
            'name': 'Deniz Kaya', 'email': 'deniz@example.com',
            'birth_date': '2005-04-12', 'city': 'İstanbul',
            'school': 'İstanbul Üniversitesi', 'requested_role': 'STUDENT',
            'password1': 'Kampus!Baglari-4729', 'password2': 'Kampus!Baglari-4729',
        }

    def register(self, **changes):
        return self.client.post(reverse('register'), {**self.payload, **changes})

    def test_form_displays_real_inputs_and_no_admin_choice(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/register.html')
        for field in self.payload:
            self.assertContains(response, f'name="{field}"')
        self.assertContains(response, 'csrfmiddlewaretoken')
        self.assertNotContains(response, 'value="ADMIN"')
        self.assertIn('no-store', response.headers['Cache-Control'])

    def test_register_creates_account_linked_profile_and_session_without_granting_role(self):
        old_profile = UserProfile.objects.create(
            name='Deniz Kaya', birth_date=date(2005, 4, 12), city='Ankara', school='Eski Okul',
        )
        response = self.register(email='  DENIZ@EXAMPLE.COM  ')
        self.assertRedirects(response, reverse('account'))
        account = get_user_model().objects.get(username='deniz@example.com')
        self.assertEqual(account.email, 'deniz@example.com')
        self.assertNotEqual(account.password, self.payload['password1'])
        self.assertTrue(account.check_password(self.payload['password1']))
        self.assertFalse(account.is_staff)
        self.assertFalse(account.is_superuser)
        self.assertFalse(account.groups.exists())
        self.assertEqual(account.portal_profile.membership_status, 'PENDING')
        self.assertEqual(account.portal_profile.requested_role, 'STUDENT')
        self.assertNotEqual(account.portal_profile.pk, old_profile.pk)
        old_profile.refresh_from_db()
        self.assertIsNone(old_profile.auth_user_id)
        self.assertEqual(old_profile.school, 'Eski Okul')
        self.assertEqual(int(self.client.session['_auth_user_id']), account.pk)

    def test_password_mismatch_preserves_public_fields_and_never_echoes_password(self):
        response = self.register(password2='Farkli!Sifre-8834')
        self.assertContains(response, 'Şifreler eşleşmiyor.', status_code=400)
        self.assertContains(response, 'value="Deniz Kaya"', status_code=400)
        self.assertNotContains(response, self.payload['password1'], status_code=400)
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(UserProfile.objects.exists())

    def test_duplicate_email_is_case_insensitive(self):
        get_user_model().objects.create_user(username='existing', email='DENIZ@example.com', password='Original!Password-1947')
        response = self.register()
        self.assertContains(response, 'bir hesap zaten var', status_code=400)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertFalse(UserProfile.objects.exists())

    def test_invalid_fields_never_create_partial_accounts(self):
        for changes, field in (
            ({'email': 'invalid'}, 'email'),
            ({'birth_date': (timezone.localdate() + timedelta(days=1)).isoformat()}, 'birth_date'),
            ({'password1': '12345678', 'password2': '12345678'}, 'password1'),
            ({'requested_role': 'ADMIN'}, 'requested_role'),
            ({'name': ' '}, 'name'),
            ({'city': ' '}, 'city'),
            ({'school': ''}, 'school'),
        ):
            with self.subTest(field=field):
                response = self.register(**changes)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.context['form'].errors)
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(UserProfile.objects.exists())

    def test_account_role_and_profile_injection_are_ignored(self):
        response = self.register(is_staff=True, is_superuser=True, groups='ADMIN', role='ADMIN', auth_user_id=9999)
        self.assertEqual(response.status_code, 302)
        account = get_user_model().objects.get()
        self.assertFalse(account.is_staff or account.is_superuser)
        self.assertFalse(account.groups.exists())
        self.assertEqual(account.portal_profile.auth_user_id, account.pk)

    def test_registration_is_csrf_protected(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse('register'), self.payload).status_code, 403)
        client.get(reverse('register'))
        token = client.cookies['csrftoken'].value
        response = client.post(reverse('register'), {**self.payload, 'csrfmiddlewaretoken': token})
        self.assertEqual(response.status_code, 302)

    def test_profile_creation_failure_rolls_back_account(self):
        with patch('core.services.registration_service.UserProfile.objects.create', side_effect=IntegrityError('profile write failed')):
            with self.assertRaises(IntegrityError):
                register_account(
                    name=self.payload['name'], email=self.payload['email'], birth_date=date(2005, 4, 12),
                    city=self.payload['city'], school=self.payload['school'], requested_role='STUDENT',
                    password=self.payload['password1'],
                )
        self.assertFalse(get_user_model().objects.exists())

    def test_register_disallows_put_and_does_not_create_second_account_when_logged_in(self):
        self.assertEqual(self.client.put(reverse('register')).status_code, 405)
        self.register()
        response = self.register(email='second@example.com')
        self.assertRedirects(response, reverse('account'))
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_account_requires_session_and_only_displays_current_profile(self):
        self.assertRedirects(self.client.get(reverse('account')), reverse('login') + '?next=/account/')
        other = UserProfile.objects.create(name='Başka Kullanıcı', birth_date=date(2000, 1, 1), city='İzmir', school='Başka Üniversite')
        self.register()
        response = self.client.get(reverse('account'), {'user_id': other.pk})
        self.assertContains(response, 'Onay bekliyor')
        self.assertNotContains(response, 'Başka Kullanıcı')
        self.assertNotContains(response, 'Başka Üniversite')

    def test_email_login_logout_and_safe_redirects(self):
        self.register()
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)
        bad = self.client.post(reverse('login'), {'username': self.payload['email'], 'password': 'wrong'})
        self.assertContains(bad, 'E-posta, kullanıcı adı veya şifre hatalı.')
        response = self.client.post(reverse('login'), {
            'username': 'DENIZ@example.com', 'password': self.payload['password1'], 'next': 'https://example.org/',
        })
        self.assertRedirects(response, reverse('account'))
        self.assertIsNotNone(authenticate(username=self.payload['email'], password=self.payload['password1']))


class MembershipReviewTestCase(TestCase):
    def setUp(self):
        self.member = register_account(
            name='Ekin Kaya', email='ekin@example.com', birth_date=date(2000, 5, 12),
            city='İstanbul', school='İstanbul Üniversitesi', requested_role='ACADEMIC',
            password='Kampus!Haberleri-5839',
        )
        self.reviewer = get_user_model().objects.create_user(username='reviewer', is_staff=True)
        self.reviewer.groups.add(ensure_admin_group())
        self.reviewer.user_permissions.add(Permission.objects.get(codename='approve_membership'))

    def test_approval_assigns_only_requested_group_and_is_not_repeatable(self):
        profile = review_membership(profile_id=self.member.portal_profile.pk, actor=self.reviewer, approve=True)
        self.assertEqual(profile.membership_status, 'APPROVED')
        self.assertEqual(list(self.member.groups.values_list('name', flat=True)), ['ACADEMIC'])
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_staff or self.member.is_superuser)
        with self.assertRaises(ValidationError):
            review_membership(profile_id=profile.pk, actor=self.reviewer, approve=True)

    def test_rejection_does_not_assign_permissions(self):
        profile = review_membership(profile_id=self.member.portal_profile.pk, actor=self.reviewer, approve=False)
        self.assertEqual(profile.membership_status, 'REJECTED')
        self.assertFalse(self.member.groups.exists())

    def test_profile_without_account_cannot_be_reviewed(self):
        profile = self.member.portal_profile
        profile.auth_user = None
        profile.save(update_fields=['auth_user'])
        with self.assertRaisesMessage(ValidationError, 'aktif bir giriş hesabı'):
            review_membership(profile_id=profile.pk, actor=self.reviewer, approve=True)
        profile.refresh_from_db()
        self.assertEqual(profile.membership_status, 'PENDING')
        self.assertFalse(self.member.groups.exists())

    def test_member_cannot_approve_own_role(self):
        with self.assertRaises(PermissionDenied):
            review_membership(profile_id=self.member.portal_profile.pk, actor=self.member, approve=True)
        self.member.portal_profile.refresh_from_db()
        self.assertEqual(self.member.portal_profile.membership_status, 'PENDING')

    def test_admin_action_approves_membership(self):
        self.client.force_login(self.reviewer)
        self.reviewer.user_permissions.add(Permission.objects.get(codename='view_userprofile'))
        response = self.client.post(reverse('admin:core_userprofile_changelist'), {
            'action': 'approve_memberships', '_selected_action': [self.member.portal_profile.pk],
        })
        self.assertEqual(response.status_code, 302)
        self.member.portal_profile.refresh_from_db()
        self.assertEqual(self.member.portal_profile.membership_status, 'APPROVED')
