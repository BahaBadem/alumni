from core.services.navigation_service import build_navigation


def portal_access(request):
    return build_navigation(request)
