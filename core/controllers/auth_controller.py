"""Kayıt, oturum ve hesap ekranlarını karşılayan Web controller'ları."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required, login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils import translation
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_safe

from core.forms import RegistrationForm
from core.models import UserProfile
from core.services.registration_service import register_account


@method_decorator(never_cache, name='dispatch')
@method_decorator(login_not_required, name='dispatch')
@method_decorator(sensitive_post_parameters('password1', 'password2'), name='dispatch')
@method_decorator(translation.override('tr'), name='dispatch')
class RegistrationController(View):
    http_method_names = ['get', 'post', 'head', 'options']

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('account')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        return render(request, 'registration/register.html', {'form': RegistrationForm()})

    def post(self, request):
        form = RegistrationForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                account = register_account(
                    name=data['name'], email=data['email'], birth_date=data['birth_date'],
                    city=data['city'], school=data['school'], requested_role=data['requested_role'],
                    password=data['password1'],
                )
            except ValidationError as error:
                for field, errors in error.message_dict.items():
                    form.add_error(field, errors)
            else:
                login(request, account)
                messages.success(request, 'Hesabın oluşturuldu. Üyelik talebin yönetici onayına iletildi.')
                return redirect('account')
        return render(request, 'registration/register.html', {'form': form}, status=400)


@never_cache
@login_required(login_url='login')
@require_safe
def account_view(request):
    from core.controllers.user_space_controller import account_dashboard
    return account_dashboard(request)
