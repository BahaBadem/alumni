from django import forms
from django.core.validators import URLValidator
from django.utils import timezone

from core.models import Announcement, JobPosting, UserProfile
from core.services.user_space_service import ANNOUNCEMENT_FIELDS, JOB_FIELDS, PROFILE_FIELDS
from core.out_services.cloudinary_service import validate_image_file


class AvatarForm(forms.Form):
    avatar = forms.FileField(
        label='Profil fotoğrafı',
        help_text='JPG, PNG veya WebP; en fazla 5 MB. Fotoğrafın mezun rehberinde görünür ve görsel bağlantısı herkese açıktır.',
        widget=forms.FileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
        error_messages={'required': 'Yüklemek için bir fotoğraf seç.'},
    )

    def clean_avatar(self):
        upload = self.cleaned_data['avatar']
        validate_image_file(upload)
        return upload


class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = PROFILE_FIELDS
        labels = {'name': 'Ad soyad', 'birth_date': 'Doğum tarihi', 'city': 'Şehir', 'school': 'Üniversite'}
        widgets = {'birth_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})}

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if len(name) < 2:
            raise forms.ValidationError('Ad soyad en az 2 karakter olmalı.')
        return name

    def clean_birth_date(self):
        birth_date = self.cleaned_data['birth_date']
        if birth_date > timezone.localdate():
            raise forms.ValidationError('Doğum tarihi gelecekte olamaz.')
        return birth_date


class ApplicationForm(forms.Form):
    cover_letter = forms.CharField(label='Ön yazı', required=False, max_length=3000, widget=forms.Textarea(attrs={'rows': 6}))
    resume_url = forms.URLField(
        label='Özgeçmiş bağlantısı', required=False, max_length=255,
        validators=[URLValidator(schemes=['http', 'https'])],
        help_text='CV bağlantın yalnızca senin ve ilan sahibinin başvuru ekranında gösterilir.',
    )


class JobForm(forms.ModelForm):
    class Meta:
        model = JobPosting
        fields = JOB_FIELDS
        labels = {'title': 'Pozisyon', 'description': 'İş tanımı', 'is_active': 'İlan yayında olsun'}
        widgets = {'deadline': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
                   'description': forms.Textarea(attrs={'rows': 6})}

    def clean_title(self):
        value = self.cleaned_data['title'].strip()
        if len(value) < 3:
            raise forms.ValidationError('Pozisyon en az 3 karakter olmalı.')
        return value

    def clean_company_name(self):
        value = self.cleaned_data['company_name'].strip()
        if len(value) < 2:
            raise forms.ValidationError('Şirket adı en az 2 karakter olmalı.')
        return value

    def clean_description(self):
        value = self.cleaned_data['description'].strip()
        if value and len(value) < 10:
            raise forms.ValidationError('İş tanımı girildiğinde en az 10 karakter olmalı.')
        return value

    def clean_deadline(self):
        value = self.cleaned_data.get('deadline')
        if value and value < timezone.localdate() and (not self.instance.pk or value != self.instance.deadline):
            raise forms.ValidationError('Yeni son başvuru tarihi geçmişte olamaz.')
        return value

    def clean_application_url(self):
        value = self.cleaned_data.get('application_url')
        if value:
            URLValidator(schemes=['http', 'https'])(value)
        return value


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ANNOUNCEMENT_FIELDS
        labels = {'author': 'Yayınlayan kişi / birim', 'is_active': 'Duyuru yayında olsun'}
        widgets = {'content': forms.Textarea(attrs={'rows': 8})}

    def clean_title(self):
        value = self.cleaned_data['title'].strip()
        if len(value) < 3:
            raise forms.ValidationError('Başlık en az 3 karakter olmalı.')
        return value

    def clean_content(self):
        value = self.cleaned_data['content'].strip()
        if len(value) < 5:
            raise forms.ValidationError('Duyuru içeriği en az 5 karakter olmalı.')
        return value
