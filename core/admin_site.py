from django.contrib import admin, messages
from django.contrib.admin.models import CHANGE, LogEntry
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.urls import path, reverse_lazy
from django.views.decorators.http import require_POST

from core.admin_forms import PortalAdminAuthenticationForm
from core.models import Announcement, Application, JobPosting, UserProfile
from core.services.admin_service import is_portal_admin
from core.services.registration_service import review_membership


class AlumniAdminSite(admin.AdminSite):
    site_header = 'Alumni Portal Yönetim'
    site_title = 'Alumni Yönetim'
    index_title = 'Yönetim paneli'
    index_template = 'admin/portal_index.html'
    login_form = PortalAdminAuthenticationForm

    def has_permission(self, request):
        return is_portal_admin(request.user)

    def get_urls(self):
        review_view = self.admin_view(require_POST(self.review_membership_view))
        review_view.login_url = reverse_lazy('admin:login', current_app=self.name)
        return [
            path('memberships/<int:profile_id>/<str:decision>/',
                 review_view, name='review_membership'),
        ] + super().get_urls()

    def index(self, request, extra_context=None):
        pending = UserProfile.objects.filter(membership_status=UserProfile.MembershipStatus.PENDING)
        context = {
            'profile_count': UserProfile.objects.count(),
            'announcement_count': Announcement.objects.count(),
            'job_count': JobPosting.objects.count(),
            'application_count': Application.objects.count(),
            'pending_count': pending.count(),
            'pending_memberships': pending.select_related('auth_user')[:8],
        }
        context.update(extra_context or {})
        return super().index(request, context)

    def review_membership_view(self, request, profile_id, decision):
        if not request.user.has_perm('core.approve_membership'):
            raise PermissionDenied
        get_object_or_404(UserProfile, pk=profile_id)
        if decision not in ('approve', 'reject'):
            return HttpResponseBadRequest('Geçersiz üyelik işlemi.')
        try:
            profile = review_membership(profile_id=profile_id, actor=request.user, approve=decision == 'approve')
        except ValidationError as error:
            messages.warning(request, ' '.join(error.messages))
        else:
            LogEntry.objects.log_actions(
                user_id=request.user.pk, queryset=[profile], action_flag=CHANGE,
                change_message=f'Üyelik talebi: {profile.get_membership_status_display()}',
            )
            messages.success(request, f'{profile.name}: {profile.get_membership_status_display()}.')
        return redirect('admin:index')
