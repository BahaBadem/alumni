"""Yanlış canlı ortam ayarlarının veri kaybıyla sonuçlanmasını önler."""

import os
from pathlib import Path
import runpy
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase


class DeploymentConfigurationTests(SimpleTestCase):
    def load_settings(self, **overrides):
        environment = {
            'DJANGO_LOAD_DOTENV': 'False',
            'RENDER': 'true',
            'SECRET_KEY': 'deployment-test-key-with-sufficient-length-983625471',
            'RENDER_EXTERNAL_HOSTNAME': 'alumni-test.onrender.com',
            'DB_ENGINE': 'django.db.backends.postgresql',
            'DB_NAME': 'alumni_test',
            **overrides,
        }
        with patch.dict(os.environ, environment, clear=True):
            return runpy.run_path(str(Path(__file__).with_name('settings.py')))

    def test_postgresql_configuration_is_preserved(self):
        configured = self.load_settings()
        self.assertEqual(configured['DATABASES']['default']['ENGINE'], 'django.db.backends.postgresql')
        self.assertEqual(configured['DATABASES']['default']['NAME'], 'alumni_test')

    def test_render_refuses_ephemeral_sqlite_database(self):
        with self.assertRaisesMessage(ImproperlyConfigured, 'PostgreSQL'):
            self.load_settings(DB_ENGINE='django.db.backends.sqlite3')

    def test_render_refuses_debug_mode(self):
        with self.assertRaisesMessage(ImproperlyConfigured, 'DEBUG=False'):
            self.load_settings(DEBUG='True')

    def test_production_requires_a_private_secret(self):
        for secret in ('', 'django-insecure-example'):
            with self.subTest(secret=secret), self.assertRaises(ImproperlyConfigured):
                self.load_settings(SECRET_KEY=secret)

    def test_production_refuses_wildcard_hosts(self):
        with self.assertRaisesMessage(ImproperlyConfigured, 'ALLOWED_HOSTS'):
            self.load_settings(ALLOWED_HOSTS='*')
