from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command, CommandError
from django.test import Client, TestCase
from django.urls import reverse

from core.admin_forms import PortalUserChangeForm
from core.models import UserProfile
from core.services.admin_service import create_portal_admin, ensure_admin_group, set_admin_role
from core.services.registration_service import register_account


class AdminPanelTestCase(TestCase):
    def setUp(self):
        self.password = 'Kontrol!Paneli-58326'
        self.admin = create_portal_admin(username='admin', password=self.password)
        self.member = register_account(
            name='Deniz Kaya', email='deniz@example.com', birth_date=date(2003, 5, 12),
            city='İstanbul', school='Test Üniversitesi', requested_role='STUDENT', password='Kampus!Baglari-6284',
        )

    def test_created_admin_has_scoped_permissions_and_preserves_existing_accounts(self):
        self.assertTrue(self.admin.is_staff)
        self.assertFalse(self.admin.is_superuser)
        self.assertTrue(self.admin.groups.filter(name='ADMIN').exists())
        self.assertTrue(self.admin.has_perm('core.approve_membership'))
        self.assertTrue(self.admin.has_perm('auth.change_user'))
        self.assertFalse(self.admin.has_perm('auth.change_permission'))
        self.assertFalse(self.admin.has_perm('auth.change_group'))
        self.assertFalse(self.admin.has_perm('auth.delete_user'))
        with self.assertRaises(ValidationError):
            create_portal_admin(username='ADMIN', password='Baska!BirSifre-5263')
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(self.password))
        self.assertTrue(self.member.check_password('Kampus!Baglari-6284'))

    def test_dashboard_shows_counts_queue_and_management_links(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, 'Portalın kontrolü sende.')
        self.assertTemplateUsed(response, 'admin/portal_index.html')
        self.assertContains(response, 'Deniz Kaya')
        self.assertContains(response, reverse('admin:auth_user_changelist'))
        self.assertEqual(response.context['pending_count'], 1)
        self.assertIn('no-store', response.headers['Cache-Control'])

    def test_plain_members_and_staff_without_admin_role_cannot_enter(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse('admin:index'))
        self.assertRedirects(response, reverse('admin:login') + '?next=/admin/')
        self.member.is_staff = True
        self.member.save(update_fields=['is_staff'])
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)
        self.member.groups.add(Group.objects.get(name='ADMIN'))
        self.member.is_staff = False
        self.member.save(update_fields=['is_staff'])
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)

    def test_username_login_works_in_portal_and_admin(self):
        response = self.client.post(reverse('login'), {'username': 'admin', 'password': self.password})
        self.assertRedirects(response, reverse('account'))
        self.assertContains(self.client.get(reverse('account')), 'Yönetim panelini aç')
        self.client.logout()
        response = self.client.post(reverse('admin:login'), {'username': 'admin', 'password': self.password, 'next': '/admin/'})
        self.assertRedirects(response, reverse('admin:index'))

    def test_native_management_forms_are_available(self):
        self.client.force_login(self.admin)
        for name in (
            'auth_user_changelist', 'auth_user_add', 'core_userprofile_changelist',
            'core_announcement_add', 'core_jobposting_add', 'core_application_changelist',
        ):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse('admin:' + name)).status_code, 200)

    def test_dashboard_approves_request_with_csrf_and_records_action(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        target = reverse('admin:review_membership', args=[self.member.portal_profile.pk, 'approve'])
        self.assertEqual(client.get(target).status_code, 405)
        self.assertEqual(client.post(target).status_code, 403)
        client.get(reverse('admin:index'))
        response = client.post(target, {'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
        self.assertRedirects(response, reverse('admin:index'))
        self.member.portal_profile.refresh_from_db()
        self.assertEqual(self.member.portal_profile.membership_status, 'APPROVED')
        self.assertTrue(self.member.groups.filter(name='STUDENT').exists())
        self.assertTrue(LogEntry.objects.filter(user=self.admin, object_id=str(self.member.portal_profile.pk)).exists())

    def test_dashboard_rejection_and_invalid_decision(self):
        self.client.force_login(self.admin)
        profile_id = self.member.portal_profile.pk
        self.assertEqual(self.client.post(reverse('admin:review_membership', args=[profile_id, 'invalid'])).status_code, 400)
        response = self.client.post(reverse('admin:review_membership', args=[profile_id, 'reject']))
        self.assertRedirects(response, reverse('admin:index'))
        self.member.portal_profile.refresh_from_db()
        self.assertEqual(self.member.portal_profile.membership_status, 'REJECTED')
        self.assertFalse(self.member.groups.exists())

    def test_ordinary_member_cannot_assign_admin_role(self):
        with self.assertRaises(PermissionDenied):
            set_admin_role(account_id=self.member.pk, actor=self.member, enabled=True)

    def test_grant_and_remove_admin_role_preserves_other_roles(self):
        alumni = Group.objects.create(name='ALUMNI')
        self.member.groups.add(alumni)
        target = set_admin_role(account_id=self.member.pk, actor=self.admin, enabled=True)
        self.assertTrue(target.is_staff)
        self.assertTrue(target.groups.filter(name='ADMIN').exists())
        target = set_admin_role(account_id=target.pk, actor=self.admin, enabled=False)
        self.assertFalse(target.is_staff)
        self.assertTrue(target.groups.filter(name='ALUMNI').exists())
        self.assertFalse(target.groups.filter(name='ADMIN').exists())

    def test_last_admin_cannot_be_removed_or_disabled(self):
        with self.assertRaises(ValidationError):
            set_admin_role(account_id=self.admin.pk, actor=self.admin, enabled=False)
        form = PortalUserChangeForm(instance=self.admin, data={'username': 'admin', 'is_active': False})
        self.assertFalse(form.is_valid())
        self.assertIn('is_active', form.errors)

    def test_user_edit_cannot_set_superuser_or_arbitrary_permissions(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('admin:auth_user_change', args=[self.member.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="is_superuser"')
        self.assertNotContains(response, 'name="user_permissions"')
        self.assertNotContains(response, 'name="groups"')
        self.client.post(reverse('admin:auth_user_change', args=[self.member.pk]), {
            'username': self.member.username, 'email': self.member.email, 'first_name': 'Deniz',
            'last_name': '', 'is_active': 'on', 'is_superuser': 'on', 'is_staff': 'on', '_save': 'Kaydet',
        })
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_superuser)
        self.assertFalse(self.member.is_staff)

    def test_technical_superuser_is_hidden_from_portal_admin(self):
        technical = get_user_model().objects.create_superuser(username='technical', password='Teknik!Hesap-6234')
        self.client.force_login(self.admin)
        response = self.client.get(reverse('admin:auth_user_change', args=[technical.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(self.admin.has_perm('auth.delete_user'))

    def test_role_management_actions_work(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('admin:auth_user_changelist'), {
            'action': 'grant_admin_role', '_selected_action': [self.member.pk],
        })
        self.assertEqual(response.status_code, 302)
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_staff)
        self.assertTrue(self.member.groups.filter(name='ADMIN').exists())

    def test_bootstrap_command_does_not_log_password(self):
        output = StringIO()
        with patch('core.management.commands.create_portal_admin.getpass', return_value='Yeni!Yonetici-82645'):
            call_command('create_portal_admin', username='second-admin', stdout=output)
        self.assertNotIn('Yeni!Yonetici-82645', output.getvalue())
        self.assertTrue(get_user_model().objects.get(username='second-admin').groups.filter(name='ADMIN').exists())
