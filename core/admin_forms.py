from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from core.services.admin_service import is_portal_admin, validate_admin_retention


class PortalAdminAuthenticationForm(AdminAuthenticationForm):
    username = forms.CharField(
        label='E-posta veya kullanıcı adı', max_length=150,
        widget=forms.TextInput(attrs={'autocomplete': 'username', 'autofocus': True, 'autocapitalize': 'none'}),
    )

    def clean_username(self):
        return self.cleaned_data['username'].strip().lower()

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not is_portal_admin(user):
            raise forms.ValidationError('Bu hesaba yönetici rolü tanımlanmamış.')


class PortalUserCreationForm(AdminUserCreationForm):
    def clean_username(self):
        self.cleaned_data['username'] = self.cleaned_data['username'].strip().lower()
        return super().clean_username()


class PortalUserChangeForm(UserChangeForm):
    def clean_username(self):
        return self.cleaned_data['username'].strip().lower()

    def clean_is_active(self):
        active = self.cleaned_data['is_active']
        validate_admin_retention(self.instance, is_active=active)
        return active
