import base64
import hashlib
import http.client
import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.models import UserProfile
from core.out_services import cloudinary_service as cloud
from core.services import avatar_service


PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNwaHAAAAIEAQFd/gSVAAAAAElFTkSuQmCC')
ASSET_ID = 'alumni/avatars/1/' + 'a' * 32
ASSET_URL = 'https://res.cloudinary.com/test-cloud/image/upload/c_fill,g_auto,h_160,w_160/' + ASSET_ID + '.png'


def image():
    return SimpleUploadedFile('photo.png', PNG, content_type='image/png')


@override_settings(
    CLOUDINARY_ENABLED=True, CLOUDINARY_CLOUD_NAME='test-cloud',
    CLOUDINARY_API_KEY='test-key', CLOUDINARY_API_SECRET='private-test-secret', CLOUDINARY_TIMEOUT='12',
)
class CloudinaryAdapterTests(SimpleTestCase):
    def setUp(self):
        network = patch('core.out_services.cloudinary_service.http.client.HTTPSConnection')
        self.factory = network.start()
        self.addCleanup(network.stop)
        self.connection = self.factory.return_value
        self.response = self.connection.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = json.dumps({'public_id': ASSET_ID, 'resource_type': 'image', 'format': 'png'}).encode()
        uuid = patch('core.out_services.cloudinary_service.uuid4', return_value=SimpleNamespace(hex='a' * 32))
        uuid.start()
        self.addCleanup(uuid.stop)

    @patch('core.out_services.cloudinary_service.time.time', return_value=1700000000)
    def test_upload_sends_signed_multipart_and_never_the_secret(self, _clock):
        result = cloud.upload_avatar(image(), account_id=1)
        self.assertEqual(result, {'public_id': ASSET_ID, 'url': ASSET_URL})
        self.factory.assert_called_once_with('api.cloudinary.com', timeout=12.0)
        args, kwargs = self.connection.request.call_args
        self.assertEqual(args, ('POST', '/v1_1/test-cloud/image/upload'))
        body = kwargs['body']
        self.assertIn(PNG, body)
        self.assertNotIn(b'private-test-secret', body)
        signed = 'allowed_formats=jpg,jpeg,png,webp&overwrite=false&public_id=' + ASSET_ID + '&timestamp=1700000000&transformation=c_limit,h_512,w_512'
        self.assertIn(hashlib.sha256((signed + 'private-test-secret').encode()).hexdigest().encode(), body)
        self.assertIn(b'filename="avatar.png"', body)
        self.connection.close.assert_called_once()

    def test_invalid_files_are_rejected_before_network(self):
        for content in (b'<svg><script>alert(1)</script></svg>', b'%PDF-1.4 data', b'not an image', b''):
            with self.subTest(content=content), self.assertRaises(ValidationError):
                cloud.upload_avatar(SimpleUploadedFile('fake.png', content), account_id=1)
        self.factory.assert_not_called()

    def test_size_limit_is_enforced_and_file_pointer_is_rewound(self):
        upload = image()
        cloud.validate_image_file(upload)
        self.assertEqual(upload.tell(), 0)
        with self.assertRaises(ValidationError):
            cloud.validate_image_file(SimpleUploadedFile('large.png', b'\x89PNG\r\n\x1a\n' + b'x' * cloud.MAX_AVATAR_BYTES))

    def test_http_errors_redirects_and_bad_json_are_sanitized_without_retries(self):
        for status in (302, 400, 401, 403, 404, 429, 500):
            self.response.status = status
            self.connection.request.reset_mock()
            with self.subTest(status=status), self.assertRaises(cloud.CloudinaryError) as raised:
                cloud.upload_avatar(image(), account_id=1)
            self.assertNotIn('private-test-secret', str(raised.exception))
            self.connection.request.assert_called_once()
        self.response.status = 200
        self.response.read.return_value = b'not-json'
        with self.assertRaises(cloud.CloudinaryError):
            cloud.upload_avatar(image(), account_id=1)

    def test_mismatched_response_asset_cannot_be_saved(self):
        for response in ({'public_id': 'someone-else', 'resource_type': 'image', 'format': 'png'}, {'public_id': ASSET_ID, 'resource_type': 'raw', 'format': 'pdf'}):
            self.response.read.return_value = json.dumps(response).encode()
            with self.assertRaises(cloud.CloudinaryError):
                cloud.upload_avatar(image(), account_id=1)

    def test_timeout_and_protocol_errors_are_sanitized(self):
        for error in (TimeoutError('private-test-secret'), http.client.RemoteDisconnected('private-test-secret')):
            self.connection.request.side_effect = error
            with self.assertRaises(cloud.CloudinaryError) as raised:
                cloud.upload_avatar(image(), account_id=1)
            self.assertNotIn('private-test-secret', str(raised.exception))

    def test_missing_or_unsafe_configuration_makes_no_request(self):
        for settings in ({'CLOUDINARY_API_SECRET': ''}, {'CLOUDINARY_ENABLED': False}, {'CLOUDINARY_CLOUD_NAME': '../other'}, {'CLOUDINARY_TIMEOUT': 'nan'}):
            with self.subTest(settings=settings), override_settings(**settings), self.assertRaises(cloud.CloudinaryError):
                cloud.upload_avatar(image(), account_id=1)
        self.factory.assert_not_called()

    def test_delete_is_signed_and_limited_to_own_avatar_namespace(self):
        self.response.read.return_value = b'{"result":"ok"}'
        cloud.delete_avatar(ASSET_ID, account_id=1)
        args, kwargs = self.connection.request.call_args
        self.assertEqual(args, ('POST', '/v1_1/test-cloud/image/destroy'))
        fields = parse_qs(kwargs['body'].decode())
        self.assertEqual(fields['public_id'], [ASSET_ID])
        self.assertEqual(fields['invalidate'], ['true'])
        self.assertNotIn('private-test-secret', kwargs['body'].decode())
        self.connection.request.reset_mock()
        with self.assertRaises(cloud.CloudinaryError):
            cloud.delete_avatar(ASSET_ID, account_id=2)
        self.connection.request.assert_not_called()


class AvatarProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='photo-member')
        self.other = get_user_model().objects.create_user(username='another-member')
        self.profile = UserProfile.objects.create(auth_user=self.user, name='Fotoğraf Üyesi', birth_date=date(2003, 4, 12), city='İstanbul', school='Test Üniversitesi')
        self.other_profile = UserProfile.objects.create(auth_user=self.other, name='Diğer Üye', birth_date=date(2003, 4, 12), city='Ankara', school='Başka Üniversite')
        self.client.force_login(self.user)
        self.route = reverse('account_profile_photo')
        upload = patch('core.services.avatar_service.cloudinary_service.upload_avatar', return_value={'public_id': ASSET_ID, 'url': ASSET_URL})
        self.upload = upload.start()
        self.addCleanup(upload.stop)
        deletion = patch('core.services.avatar_service.cloudinary_service.delete_avatar')
        self.delete = deletion.start()
        self.addCleanup(deletion.stop)

    def test_profile_form_exposes_multipart_photo_upload_without_secrets(self):
        response = self.client.get(reverse('account_profile'))
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.assertContains(response, 'name="avatar"')
        self.assertNotContains(response, 'CLOUDINARY_API_SECRET')

    def test_upload_is_bound_to_session_and_does_not_modify_other_profile(self):
        response = self.client.post(self.route, {'avatar': image(), 'user_id': self.other.pk, 'profile_id': self.other_profile.pk})
        self.assertRedirects(response, reverse('account_profile'))
        self.profile.refresh_from_db()
        self.other_profile.refresh_from_db()
        self.assertEqual(self.profile.avatar_public_id, ASSET_ID)
        self.assertEqual(self.other_profile.avatar_url, '')
        self.assertEqual(self.upload.call_args.kwargs['account_id'], self.user.pk)

    def test_upload_failure_keeps_previous_photo_and_shows_error(self):
        self.profile.avatar_url, self.profile.avatar_public_id = ASSET_URL, ASSET_ID
        self.profile.save()
        self.upload.side_effect = cloud.CloudinaryError('Fotoğraf servisine ulaşılamadı.')
        response = self.client.post(self.route, {'avatar': image()})
        self.assertContains(response, 'Fotoğraf servisine ulaşılamadı.', status_code=400)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.avatar_url, ASSET_URL)
        self.delete.assert_not_called()

    def test_existing_photo_is_deleted_only_after_new_photo_commit(self):
        self.profile.avatar_public_id = 'alumni/avatars/1/' + 'b' * 32
        self.profile.save()
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.route, {'avatar': image()})
            self.delete.assert_not_called()
        self.delete.assert_called_once_with('alumni/avatars/1/' + 'b' * 32, account_id=self.user.pk)

    def test_remove_clears_profile_and_only_deletes_its_own_asset(self):
        self.profile.avatar_url, self.profile.avatar_public_id = ASSET_URL, ASSET_ID
        self.profile.save()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.route, {'action': 'remove', 'public_id': 'someone-else'})
        self.assertRedirects(response, reverse('account_profile'))
        self.profile.refresh_from_db()
        self.assertEqual((self.profile.avatar_url, self.profile.avatar_public_id), ('', ''))
        self.delete.assert_called_once_with(ASSET_ID, account_id=self.user.pk)

    def test_cleanup_failure_does_not_break_saved_photo_or_leak_secret(self):
        self.profile.avatar_public_id = ASSET_ID
        self.profile.save()
        self.delete.side_effect = cloud.CloudinaryError('private-test-secret')
        with self.assertLogs('core.services.avatar_service', level='WARNING') as logs:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(self.route, {'action': 'remove'})
        self.assertEqual(response.status_code, 302)
        self.assertNotIn('private-test-secret', ''.join(logs.output))

    def test_database_failure_cleans_up_uploaded_asset(self):
        with patch('core.services.avatar_service.UserProfile.save', side_effect=DatabaseError('write failed')):
            with self.assertRaises(DatabaseError):
                avatar_service.save_avatar(self.user, image())
        self.delete.assert_called_once_with(ASSET_ID, account_id=self.user.pk)

    def test_invalid_file_and_unknown_action_do_not_call_provider(self):
        for payload in ({'avatar': SimpleUploadedFile('fake.png', b'<script>bad</script>')}, {'action': 'unknown'}):
            self.assertEqual(self.client.post(self.route, payload).status_code, 400)
        self.upload.assert_not_called()

    def test_csrf_and_post_only_access(self):
        self.assertEqual(self.client.get(self.route).status_code, 405)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.route, {'avatar': image()}).status_code, 403)
        client.get(reverse('account_profile'))
        response = client.post(self.route, {'avatar': image(), 'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
        self.assertEqual(response.status_code, 302)

    def test_missing_profile_cannot_upload(self):
        self.profile.delete()
        self.assertEqual(self.client.post(self.route, {'avatar': image()}).status_code, 403)
        self.upload.assert_not_called()

    def test_avatar_appears_on_account_and_directory(self):
        self.user.groups.add(Group.objects.get_or_create(name='ALUMNI')[0])
        self.profile.avatar_url, self.profile.avatar_public_id = ASSET_URL, ASSET_ID
        self.profile.save()
        self.assertContains(self.client.get(reverse('account')), ASSET_URL)
        self.assertContains(self.client.get(reverse('users_page')), ASSET_URL)

    def test_normal_profile_edits_cannot_inject_photo_fields(self):
        self.client.post(reverse('account_profile'), {
            'name': 'Yeni Ad', 'birth_date': '2003-04-12', 'city': 'İstanbul', 'school': 'Test Üniversitesi',
            'avatar_url': 'https://attacker.example/image.svg', 'avatar_public_id': 'someone-else',
        })
        self.profile.refresh_from_db()
        self.assertEqual((self.profile.avatar_url, self.profile.avatar_public_id), ('', ''))
