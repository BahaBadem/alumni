"""Portal kayıt ve e-posta ile giriş formları."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.utils import timezone, translation

from core.models import UserProfile
from core.services.registration_service import validate_registration


class RegistrationForm(forms.Form):
    name = forms.CharField(
        label="Ad soyad", min_length=2, max_length=150,
        widget=forms.TextInput(attrs={'autocomplete': 'name', 'placeholder': 'Adın ve soyadın'}),
    )
    email = forms.EmailField(
        label="E-posta adresi", max_length=150,
        help_text="Hesabına bu adresle giriş yapacaksın.",
        widget=forms.EmailInput(attrs={'autocomplete': 'username', 'placeholder': 'ornek@universite.edu.tr', 'autocapitalize': 'none'}),
    )
    birth_date = forms.DateField(
        label="Doğum tarihi", input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'autocomplete': 'bday'}),
    )
    city = forms.CharField(
        label="Şehir", max_length=100,
        widget=forms.TextInput(attrs={'autocomplete': 'address-level1', 'placeholder': 'Yaşadığın şehir'}),
    )
    school = forms.CharField(
        label="Üniversite", min_length=2, max_length=200,
        widget=forms.TextInput(attrs={'autocomplete': 'organization', 'placeholder': 'Okuduğun veya mezun olduğun üniversite'}),
    )
    requested_role = forms.ChoiceField(
        label="Üyelik türü", choices=UserProfile.MembershipRole.choices,
        widget=forms.RadioSelect,
    )
    password1 = forms.CharField(
        label="Şifre", strip=False, max_length=128,
        help_text="En az 8 karakter kullan. Yalnızca rakamlardan oluşan, yaygın veya kişisel bilgilerine benzeyen şifreler kabul edilmez.",
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'minlength': 8}),
    )
    password2 = forms.CharField(
        label="Şifre tekrar", strip=False, max_length=128,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'minlength': 8}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['birth_date'].widget.attrs['max'] = timezone.localdate().isoformat()
        for field in self.fields.values():
            field.error_messages['required'] = 'Bu alanı doldur.'
            field.error_messages['min_length'] = 'Bu alan en az %(limit_value)s karakter olmalı.'
            field.error_messages['max_length'] = 'Bu alan en fazla %(limit_value)s karakter olabilir.'
        self.fields['email'].error_messages['invalid'] = 'Geçerli bir e-posta adresi gir.'
        self.fields['birth_date'].error_messages['invalid'] = 'Geçerli bir doğum tarihi gir.'
        self.fields['requested_role'].error_messages['invalid_choice'] = 'Öğrenci, mezun veya akademisyen seç.'

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('password1') and cleaned.get('password2'):
            if cleaned['password1'] != cleaned['password2']:
                self.add_error('password2', 'Şifreler eşleşmiyor.')
        if all(key in cleaned for key in ('name', 'email', 'birth_date', 'city', 'school', 'requested_role', 'password1')):
            try:
                with translation.override('tr'):
                    cleaned.update(validate_registration(
                        name=cleaned['name'], email=cleaned['email'], birth_date=cleaned['birth_date'],
                        city=cleaned['city'], school=cleaned['school'],
                        requested_role=cleaned['requested_role'], password=cleaned['password1'],
                    ))
            except ValidationError as error:
                for field, messages in error.message_dict.items():
                    self.add_error(field, messages)
        return cleaned


class PortalAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="E-posta veya kullanıcı adı", max_length=150,
        widget=forms.TextInput(attrs={'autocomplete': 'username', 'autofocus': True, 'autocapitalize': 'none'}),
        error_messages={'required': 'E-posta adresini veya kullanıcı adını gir.'},
    )
    password = forms.CharField(
        label="Şifre", strip=False, max_length=128,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
        error_messages={'required': 'Şifreni gir.'},
    )
    error_messages = {
        'invalid_login': 'E-posta, kullanıcı adı veya şifre hatalı.',
        'inactive': 'Bu hesap şu anda aktif değil.',
    }

    def clean_username(self):
        return self.cleaned_data['username'].strip().lower()


class PortalPasswordResetForm(forms.Form):
    email = forms.EmailField(
        label='E-posta adresi', max_length=254,
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email', 'autofocus': True,
            'autocapitalize': 'none', 'placeholder': 'Hesabının e-posta adresi',
        }),
        error_messages={
            'required': 'E-posta adresini gir.',
            'invalid': 'Geçerli bir e-posta adresi gir.',
        },
    )

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class PortalSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, label in (('new_password1', 'Yeni şifre'), ('new_password2', 'Yeni şifre tekrar')):
            field = self.fields[name]
            field.label = label
            field.max_length = 128
            field.validators.append(MaxLengthValidator(128))
            field.widget.attrs.update({'autocomplete': 'new-password', 'minlength': 8, 'maxlength': 128})
            field.error_messages['required'] = 'Bu alanı doldur.'
        self.fields['new_password1'].help_text = 'En az 8 karakter kullan; yaygın veya yalnızca rakamlardan oluşan şifrelerden kaçın.'
