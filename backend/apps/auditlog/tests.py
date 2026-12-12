import tempfile
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import TestCase, override_settings


class DualMediaStorageTests(TestCase):
    """`dual` mode writes to Supabase and the Render disk mirror."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

        root = Path(self._tmp.name)
        self.primary_dir = root / 'supabase'
        self.secondary_dir = root / 'render-disk'
        self.primary_dir.mkdir(parents=True)
        self.secondary_dir.mkdir(parents=True)

        self._settings_override = override_settings(
            STORAGES={
                'default': {'BACKEND': 'config.storage.DualMediaStorage'},
                'staticfiles': {
                    'BACKEND': (
                        'django.contrib.staticfiles.storage.StaticFilesStorage'
                    )
                },
                'supabase': {
                    'BACKEND': 'django.core.files.storage.FileSystemStorage',
                    'OPTIONS': {
                        'location': str(self.primary_dir),
                        'base_url': '/cloud/',
                    },
                },
                'localdisk': {
                    'BACKEND': 'django.core.files.storage.FileSystemStorage',
                    'OPTIONS': {
                        'location': str(self.secondary_dir),
                        'base_url': '/media/',
                    },
                },
            },
            MEDIA_ROOT=self.secondary_dir,
        )
        self._settings_override.enable()
        self.addCleanup(self._settings_override.disable)

    def test_upload_is_written_to_both_backends(self):
        name = default_storage.save('products/demo.txt', ContentFile(b'hello'))

        self.assertTrue((self.primary_dir / name).exists())
        self.assertTrue((self.secondary_dir / name).exists())
        self.assertTrue(default_storage.exists(name))

    def test_reads_from_local_mirror_when_primary_is_missing(self):
        name = default_storage.save('products/demo.txt', ContentFile(b'hello'))
        (self.primary_dir / name).unlink()

        self.assertTrue(default_storage.exists(name))
        with default_storage.open(name, 'rb') as handle:
            self.assertEqual(handle.read(), b'hello')

    def test_delete_removes_file_from_both_backends(self):
        name = default_storage.save('products/demo.txt', ContentFile(b'hello'))

        default_storage.delete(name)

        self.assertFalse((self.primary_dir / name).exists())
        self.assertFalse((self.secondary_dir / name).exists())
        self.assertFalse(default_storage.exists(name))
