"""Anonim kullanıcılara açık parola sıfırlama sayfaları."""

from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import PasswordResetCompleteView, PasswordResetConfirmView, PasswordResetDoneView
from django.urls import reverse_lazy
from django.utils import translation
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic.edit import FormView

from core.forms import PortalPasswordResetForm, PortalSetPasswordForm
from core.services.password_reset_service import request_password_reset


class PasswordResetPageMixin:
    @method_decorator(login_not_required)
    @method_decorator(never_cache)
    @method_decorator(translation.override('tr'))
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response


class PortalPasswordResetView(PasswordResetPageMixin, FormView):
    template_name = 'registration/password_reset_form.html'
    form_class = PortalPasswordResetForm
    success_url = reverse_lazy('password_reset_done')
    http_method_names = ['get', 'post', 'head', 'options']

    def form_valid(self, form):
        request_password_reset(form.cleaned_data['email'])
        return super().form_valid(form)


class PortalPasswordResetDoneView(PasswordResetPageMixin, PasswordResetDoneView):
    template_name = 'registration/password_reset_done.html'


class PortalPasswordResetConfirmView(PasswordResetPageMixin, PasswordResetConfirmView):
    template_name = 'registration/password_reset_confirm.html'
    form_class = PortalSetPasswordForm
    http_method_names = ['get', 'post', 'head', 'options']

    def get_user(self, uidb64):
        user = super().get_user(uidb64)
        # Daha sonra pasifleştirilen veya parolası kapatılan hesabı açmaz.
        return user if user and user.is_active and user.has_usable_password() else None


class PortalPasswordResetCompleteView(PasswordResetPageMixin, PasswordResetCompleteView):
    template_name = 'registration/password_reset_complete.html'
