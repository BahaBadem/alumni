from getpass import getpass

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from core.services.admin_service import create_portal_admin


class Command(BaseCommand):
    help = 'ADMIN rolüne sahip bir portal hesabı oluşturur; superuser yetkisi vermez.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='admin')
        parser.add_argument('--email', default='')

    def handle(self, *args, **options):
        password = getpass('Şifre: ')
        if password != getpass('Şifre tekrar: '):
            raise CommandError('Şifreler eşleşmiyor.')
        try:
            account = create_portal_admin(username=options['username'], email=options['email'], password=password)
        except ValidationError as error:
            raise CommandError(' '.join(error.messages)) from error
        self.stdout.write(self.style.SUCCESS(f'{account.get_username()} hesabı ADMIN rolüyle oluşturuldu.'))
