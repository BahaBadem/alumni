from functools import wraps

from django.core.exceptions import PermissionDenied
from django.http import HttpResponseNotAllowed

from core.services.admin_service import is_portal_admin


def portal_web(section):
    """Yönetim görünümleri ile üyelerin salt okunur görünümlerini ayırır."""
    def decorate(view):
        @wraps(view)
        def dispatch(request, *args, **kwargs):
            if is_portal_admin(getattr(request, 'user', None)):
                return view(request, *args, **kwargs)
            if request.method not in ('GET', 'HEAD'):
                raise PermissionDenied
            if request.path_info.rstrip('/').split('/')[-1] in ('create', 'update', 'patch', 'delete'):
                return HttpResponseNotAllowed(['POST'])
            from core.controllers import user_space_controller as pages
            reader = {'users': pages.portal_directory, 'jobs': pages.portal_jobs,
                      'announcements': pages.portal_announcements, 'applications': pages.portal_applications}[section]
            return reader(request, *args, **kwargs)
        return dispatch
    return decorate
