from datetime import date
from html.parser import HTMLParser

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import RequestFactory, TestCase
from django.urls import reverse

from core.models import JobPosting, UserProfile
from core.services.admin_service import ensure_admin_group
from core.services.navigation_service import build_navigation


class NavigationParser(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.in_menu = False
        self.links = []
        self.forms = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'nav':
            self.in_menu = attrs.get('aria-label') == 'Ana gezinme'
        elif self.in_menu and tag == 'a':
            self.links.append(attrs)
        elif self.in_menu and tag == 'form':
            self.forms.append(attrs)

    def handle_endtag(self, tag):
        if tag == 'nav':
            self.in_menu = False


class NavigationTestCase(TestCase):
    def setUp(self):
        self.member = get_user_model().objects.create_user(username='member@example.com')
        self.profile = UserProfile.objects.create(
            auth_user=self.member, name='Deniz Kaya', birth_date=date(2003, 5, 12),
            city='İstanbul', school='Test Üniversitesi', requested_role='STUDENT', membership_status='PENDING',
        )

    def assign_roles(self, *roles):
        self.member.groups.set([Group.objects.get_or_create(name=role)[0] for role in roles])
        self.client.force_login(self.member)

    def menu(self, route='/'):
        response = self.client.get(route)
        self.assertEqual(response.status_code, 200)
        return response, {item['key']: item for item in response.context['navigation_items']}

    def test_guest_only_sees_public_links_and_registration(self):
        response, items = self.menu()
        self.assertEqual(set(items), {'home', 'about', 'register', 'login'})
        parsed = NavigationParser(response.content.decode())
        self.assertEqual({item['href'] for item in parsed.links}, {'/', '/about/', '/register/', '/login/'})
        self.assertFalse(parsed.forms)
        self.assertFalse(response.context['portal_cards'])
        self.assertEqual(response.context['portal_primary_action']['url'], reverse('register'))

    def test_requested_or_unknown_role_only_has_basic_member_navigation(self):
        self.profile.requested_role = 'ALUMNI'
        self.profile.save(update_fields=['requested_role'])
        self.assign_roles('UNKNOWN')
        response, items = self.menu()
        self.assertEqual(set(items), {'home', 'users', 'announcements', 'jobs', 'applications', 'about', 'account', 'logout'})
        self.assertEqual({card['key'] for card in response.context['portal_cards']}, {'users', 'announcements', 'jobs', 'applications'})
        self.assertEqual(response.context['portal_primary_action']['url'], reverse('jobs_page'))
        self.assertNotIn('my_jobs', items)
        self.assertNotIn('my_announcements', items)
        self.assertNotIn('admin', items)

    def test_student_sees_only_their_own_applications_link(self):
        self.assign_roles('STUDENT')
        response, items = self.menu()
        self.assertTrue({'users', 'announcements', 'jobs', 'applications'}.issubset(items))
        self.assertEqual(items['applications']['label'], 'Başvurularım')
        self.assertEqual(items['applications']['url'], reverse('my_applications'))
        self.assertNotIn('my_jobs', items)
        self.assertNotIn('admin', items)
        cards = {card['key']: card for card in response.context['portal_cards']}
        self.assertEqual(cards['applications']['url'], items['applications']['url'])

    def test_alumni_gets_personal_jobs_and_applications_from_their_own_profile(self):
        other = UserProfile.objects.create(name='Başka Üye', birth_date=date(2000, 1, 1), city='İzmir', school='Başka Okul')
        self.assign_roles('ALUMNI')
        _, items = self.menu('/?user_id=' + str(other.pk))
        self.assertEqual(items['my_jobs']['url'], reverse('my_jobs'))
        self.assertEqual(items['applications']['url'], reverse('my_applications'))

    def test_academic_has_personal_applications_and_announcement_links(self):
        self.assign_roles('ACADEMIC')
        response, items = self.menu()
        self.assertTrue({'users', 'announcements', 'jobs'}.issubset(items))
        self.assertEqual(items['applications']['url'], reverse('my_applications'))
        self.assertIn('my_announcements', items)
        self.assertNotIn('my_jobs', items)
        self.assertNotIn('admin', items)
        self.assertIn('applications', {card['key'] for card in response.context['portal_cards']})

    def test_admin_has_global_management_and_admin_footer_links(self):
        self.member.is_staff = True
        self.member.save(update_fields=['is_staff'])
        self.member.groups.add(ensure_admin_group())
        self.client.force_login(self.member)
        response, items = self.menu()
        self.assertEqual(items['admin']['url'], reverse('admin:index'))
        self.assertEqual(items['applications']['url'], reverse('applications_page'))
        self.assertEqual(items['applications']['label'], 'Başvurular')
        self.assertEqual(response.context['portal_primary_action']['url'], reverse('admin:index'))
        self.assertIn('api_docs', {item['key'] for item in response.context['footer_navigation_items']})

    def test_staff_flag_or_admin_group_alone_is_not_admin_navigation(self):
        self.member.is_staff = True
        self.member.save(update_fields=['is_staff'])
        self.client.force_login(self.member)
        _, items = self.menu()
        self.assertNotIn('admin', items)
        self.member.is_staff = False
        self.member.save(update_fields=['is_staff'])
        self.member.groups.add(Group.objects.create(name='ADMIN'))
        _, items = self.menu()
        self.assertNotIn('admin', items)
        self.assertIn('users', items)
        self.assertNotIn('my_jobs', items)

    def test_superuser_uses_admin_navigation_without_group_membership(self):
        self.member.is_staff = self.member.is_superuser = True
        self.member.save(update_fields=['is_staff', 'is_superuser'])
        self.client.force_login(self.member)
        _, items = self.menu()
        self.assertIn('admin', items)
        self.assertEqual(items['applications']['url'], reverse('applications_page'))

    def test_multiple_community_roles_combine_without_duplicate_links(self):
        self.assign_roles('ALUMNI', 'STUDENT', 'ACADEMIC')
        response, items = self.menu()
        self.assertIn('my_jobs', items)
        self.assertIn('applications', items)
        links = response.context['navigation_items']
        self.assertEqual(len(links), len(items))
        self.assertEqual(len({item['url'] for item in links}), len(links))

    def test_missing_profile_does_not_fall_back_to_other_members_records(self):
        self.profile.auth_user = None
        self.profile.save(update_fields=['auth_user'])
        self.assign_roles('ALUMNI')
        _, items = self.menu()
        self.assertIn('jobs', items)
        self.assertNotIn('my_jobs', items)
        self.assertNotIn('applications', items)

    def test_group_changes_are_reflected_on_the_next_request(self):
        self.client.force_login(self.member)
        _, items = self.menu()
        self.assertIn('jobs', items)
        self.assertNotIn('my_jobs', items)
        self.member.groups.add(Group.objects.create(name='ALUMNI'))
        _, items = self.menu()
        self.assertIn('my_jobs', items)
        self.member.groups.clear()
        _, items = self.menu()
        self.assertNotIn('my_jobs', items)

    def test_header_footer_and_logout_are_shared_by_home_and_interior_pages(self):
        self.assign_roles('STUDENT')
        home, _ = self.menu()
        about, _ = self.menu('/about/')
        home_menu, about_menu = NavigationParser(home.content.decode()), NavigationParser(about.content.decode())
        self.assertEqual([link['href'] for link in home_menu.links], [link['href'] for link in about_menu.links])
        for parsed in (home_menu, about_menu):
            self.assertEqual(parsed.forms, [{'class': 'portal-logout', 'method': 'post', 'action': reverse('logout')}])
            self.assertNotIn(reverse('logout'), {link['href'] for link in parsed.links})
        self.assertContains(home, 'csrfmiddlewaretoken')
        self.assertNotIn('api_docs', {item['key'] for item in home.context['footer_navigation_items']})

    def test_current_page_tracks_nested_routes_and_auth_pages(self):
        for route, expected in (('/', 'home'), ('/about', 'about'), ('/login/', 'login'), ('/register/', 'register')):
            response, _ = self.menu(route)
            active = [item['key'] for item in response.context['navigation_items'] if item['active']]
            self.assertEqual(active, [expected])
        self.assign_roles('ALUMNI')
        job = JobPosting.objects.create(poster=self.profile, title='Yazılım Stajı', company_name='Test Şirketi', contact_email='test@example.com')
        for route, expected in (
            (reverse('my_jobs'), 'my_jobs'),
            (reverse('my_job_edit', args=[job.pk]), 'my_jobs'),
            (reverse('my_applications'), 'applications'),
            ('/account/', 'account'),
        ):
            response, _ = self.menu(route)
            parsed = NavigationParser(response.content.decode())
            self.assertEqual([link['href'] for link in parsed.links if link.get('aria-current') == 'page'],
                             [next(item['url'] for item in response.context['navigation_items'] if item['key'] == expected)])

    def test_inactive_user_has_only_guest_navigation(self):
        self.member.is_active = False
        request = RequestFactory().get('/')
        request.user = self.member
        self.assertEqual({item['key'] for item in build_navigation(request)['navigation_items']}, {'home', 'about', 'register', 'login'})
