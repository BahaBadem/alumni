from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import ValidationError
from django.db import transaction
from .admin_forms import PortalUserChangeForm, PortalUserCreationForm
from .models import UserProfile, Announcement, JobPosting, Application
from .services.admin_service import set_admin_role
from .services.registration_service import review_membership


Account = get_user_model()
if admin.site.is_registered(Account):
    admin.site.unregister(Account)


@admin.register(Account)
class PortalUserAdmin(UserAdmin):
    form = PortalUserChangeForm
    add_form = PortalUserCreationForm
    list_display = ('username', 'email', 'first_name', 'portal_roles', 'is_active', 'date_joined')
    list_filter = ('is_active', 'groups')
    readonly_fields = ('is_staff', 'portal_roles', 'last_login', 'date_joined')
    fieldsets = (
        ('Giriş bilgileri', {'fields': ('username', 'password')}),
        ('Kişisel bilgiler', {'fields': ('first_name', 'last_name', 'email')}),
        ('Hesap durumu', {'fields': ('is_active', 'is_staff', 'portal_roles')}),
        ('Tarihler', {'fields': ('last_login', 'date_joined')}),
    )
    actions = ('grant_admin_role', 'remove_admin_role')

    @admin.display(description='Roller')
    def portal_roles(self, obj):
        return ', '.join(obj.groups.values_list('name', flat=True)) or 'Rol atanmamış'

    def get_queryset(self, request):
        queryset = super().get_queryset(request).prefetch_related('groups')
        return queryset if request.user.is_superuser else queryset.filter(is_superuser=False)

    def has_delete_permission(self, request, obj=None):
        return False

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        with transaction.atomic():
            if request.method == 'POST':
                list(Account.objects.select_for_update().filter(groups__name='ADMIN').order_by('pk'))
            return super().changeform_view(request, object_id, form_url, extra_context)

    def _change_admin_role(self, request, queryset, enabled):
        for account_id in queryset.values_list('pk', flat=True):
            try:
                account = set_admin_role(account_id=account_id, actor=request.user, enabled=enabled)
            except ValidationError as error:
                self.message_user(request, ' '.join(error.messages), level='WARNING')
            else:
                self.log_change(request, account, 'Yönetici rolü verildi.' if enabled else 'Yönetici rolü kaldırıldı.')
                self.message_user(request, f'{account.get_username()}: yönetici rolü güncellendi.')

    @admin.action(description='Seçili hesaplara yönetici rolü ver', permissions=['change'])
    def grant_admin_role(self, request, queryset):
        self._change_admin_role(request, queryset, enabled=True)

    @admin.action(description='Seçili hesaplardan yönetici rolünü kaldır', permissions=['change'])
    def remove_admin_role(self, request, queryset):
        self._change_admin_role(request, queryset, enabled=False)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'school', 'city', 'requested_role', 'membership_status', 'created_at')
    search_fields = ('name', 'school', 'city')
    list_filter = ('membership_status', 'requested_role', 'school', 'city', 'created_at')
    ordering = ('-created_at',)
    readonly_fields = ('auth_user', 'requested_role', 'membership_status')
    actions = ('approve_memberships', 'reject_memberships')
    list_select_related = ('auth_user',)

    def has_approve_membership_permission(self, request):
        return request.user.has_perm('core.approve_membership')

    def _review_memberships(self, request, queryset, approve):
        reviewed = skipped = 0
        for profile_id in queryset.values_list('pk', flat=True):
            try:
                review_membership(profile_id=profile_id, actor=request.user, approve=approve)
            except ValidationError:
                skipped += 1
            else:
                reviewed += 1
        self.message_user(request, f'{reviewed} üyelik talebi değerlendirildi. {skipped} uygun olmayan kayıt atlandı.')

    @admin.action(description='Seçili üyelik taleplerini onayla', permissions=['approve_membership'])
    def approve_memberships(self, request, queryset):
        self._review_memberships(request, queryset, approve=True)

    @admin.action(description='Seçili üyelik taleplerini reddet', permissions=['approve_membership'])
    def reject_memberships(self, request, queryset):
        self._review_memberships(request, queryset, approve=False)


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'category', 'author', 'is_active', 'created_at')
    search_fields = ('title', 'content', 'author')
    list_filter = ('category', 'is_active', 'created_at')
    list_editable = ('is_active',)
    ordering = ('-created_at',)


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'company_name', 'employment_type', 'location', 'is_active', 'deadline', 'created_at')
    search_fields = ('title', 'company_name', 'description', 'location')
    list_filter = ('employment_type', 'is_active', 'deadline', 'created_at')
    list_editable = ('is_active',)
    ordering = ('-created_at',)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'job', 'applicant', 'status', 'created_at')
    search_fields = ('job__title', 'job__company_name', 'applicant__name', 'cover_letter')
    list_filter = ('status', 'created_at')
    list_editable = ('status',)
    ordering = ('-created_at',)
