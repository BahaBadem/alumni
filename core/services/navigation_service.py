"""Aktif oturum, profil ve Django gruplarından portalın gezinme öğelerini oluşturur."""

from django.urls import reverse

from core.models import UserProfile
from core.services.admin_service import is_portal_admin


MEMBER_LINKS = (
    ('users', 'Mezunlar', 'users_page'),
    ('announcements', 'Duyurular', 'announcements_page'),
    ('jobs', 'İş ilanları', 'jobs_page'),
)
CARD_DETAILS = {
    'users': ('alumni', 'Mezun profillerini incele.'),
    'announcements': ('announcements', 'Üniversite ve topluluk haberlerini oku.'),
    'jobs': ('jobs', 'İş ve staj fırsatlarını incele.'),
    'applications': ('applications', 'Başvurularını takip et.'),
}


def _active_section(request, profile_id):
    parts = request.path_info.strip('/').split('/')
    if parts[0] == 'account' and len(parts) > 1:
        return {'jobs': 'my_jobs', 'applications': 'applications', 'announcements': 'my_announcements'}.get(parts[1], 'account')
    if parts[0] == 'users' and len(parts) > 2:
        if parts[2] == 'jobs':
            return 'my_jobs' if parts[1] == str(profile_id) else 'jobs'
        if parts[2] == 'applications':
            return 'applications'
    return {
        '': 'home', 'users': 'users', 'announcements': 'announcements',
        'jobs': 'jobs', 'applications': 'applications', 'about': 'about',
        'account': 'account', 'register': 'register', 'login': 'login',
        'admin': 'admin', 'api': 'api_docs',
    }.get(parts[0])


def build_navigation(request):
    user = getattr(request, 'user', None)
    signed_in = bool(user and user.is_authenticated and user.is_active)
    roles = frozenset(group.name for group in user.groups.all()) if signed_in else frozenset()
    admin = is_portal_admin(user, roles=roles)
    community_roles = roles.intersection(UserProfile.MembershipRole.values)
    profile_id = None
    if signed_in:
        profile_id = UserProfile.objects.filter(auth_user_id=user.pk).values_list('pk', flat=True).first()
    section = _active_section(request, profile_id)

    def item(key, label, route, **kwargs):
        return {
            'key': key, 'label': label, 'url': reverse(route, kwargs=kwargs or None),
            'active': section == key, 'method': 'get',
        }

    home = item('home', 'Ana sayfa', 'home')
    about = item('about', 'Hakkımızda', 'about')
    items = [home]
    if signed_in:
        items.extend(item(*definition) for definition in MEMBER_LINKS)
    if not admin and profile_id and 'ALUMNI' in community_roles:
        items.append(item('my_jobs', 'İlanlarım', 'my_jobs'))
    if not admin and profile_id and 'ACADEMIC' in community_roles:
        items.append(item('my_announcements', 'Duyurularım', 'my_announcements'))
    if admin:
        items.append(item('applications', 'Başvurular', 'applications_page'))
    elif profile_id:
        items.append(item('applications', 'Başvurularım', 'my_applications'))
    items.append(about)
    if admin:
        items.append(item('admin', 'Yönetim paneli', 'admin:index'))
    if signed_in:
        items.append(item('account', 'Hesabım', 'account'))
        items.append({**item('logout', 'Çıkış yap', 'logout'), 'method': 'post'})
    else:
        items.extend((item('register', 'Kayıt ol', 'register'), item('login', 'Giriş yap', 'login')))

    footer = [home, about]
    if admin:
        footer.append(item('api_docs', 'API belgeleri', 'swagger_ui'))
    cards = [
        {**entry, 'color': CARD_DETAILS[entry['key']][0],
         'description': ('İlanlara yapılan başvuruları yönet.' if admin and entry['key'] == 'applications'
                         else CARD_DETAILS[entry['key']][1])}
        for entry in items if entry['key'] in CARD_DETAILS
    ]
    if admin:
        primary_action = item('admin', 'Yönetim panelini aç', 'admin:index')
    elif signed_in:
        primary_action = item('jobs', 'İş ve staj ilanlarını gör', 'jobs_page')
    else:
        primary_action = item('register', 'Topluluğa katıl', 'register')
    account_items = [item('overview', 'Genel bakış', 'account'), item('profile', 'Profilim', 'account_profile'),
                     item('security', 'Güvenlik', 'account_security')]
    if profile_id:
        account_items.append(item('personal_applications', 'Başvurularım', 'my_applications'))
    if profile_id and 'ALUMNI' in community_roles:
        account_items.append(item('personal_jobs', 'İlanlarım', 'my_jobs'))
    if profile_id and 'ACADEMIC' in community_roles:
        account_items.append(item('personal_announcements', 'Duyurularım', 'my_announcements'))
    for entry in account_items:
        entry['active'] = request.path_info == entry['url'] if entry['key'] == 'overview' else request.path_info.startswith(entry['url'])
    return {
        'can_access_admin': admin,
        'navigation_items': items,
        'footer_navigation_items': footer,
        'portal_cards': cards,
        'portal_primary_action': primary_action,
        'account_navigation': account_items,
    }
