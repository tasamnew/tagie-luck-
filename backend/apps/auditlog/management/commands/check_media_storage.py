"""Verify that the configured media storage can write, read and serve files."""

from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

TEST_PATH = 'healthchecks/storage-check.txt'
TEST_PAYLOAD = b'TAGIE LUCK media storage health check\n'


class Command(BaseCommand):
    help = (
        'Write, read, publicly fetch and delete a small file using the active '
        'media storage backend.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--keep',
            action='store_true',
            help='Keep the test file instead of deleting it afterwards.',
        )
        parser.add_argument(
            '--skip-public-check',
            action='store_true',
            help='Do not fetch the generated URL over HTTP.',
        )

    def handle(self, *args, **options):
        storage = default_storage

        self.stdout.write(f'Backend:  {storage.__class__.__module__}.{storage.__class__.__name__}')
        self.stdout.write(f'Mode:     {settings.MEDIA_STORAGE_BACKEND}')
        self.stdout.write(f'MEDIA_URL: {settings.MEDIA_URL}')

        saved_name = storage.save(TEST_PATH, ContentFile(TEST_PAYLOAD))
        self.stdout.write(self.style.SUCCESS(f'Write OK: {saved_name}'))

        try:
            with storage.open(saved_name, 'rb') as handle:
                data = handle.read()
            if data != TEST_PAYLOAD:
                raise CommandError('Read-back contents do not match the uploaded file.')
            self.stdout.write(self.style.SUCCESS('Read OK: contents match'))
        except Exception as exc:
            self._cleanup(storage, saved_name, options['keep'])
            raise CommandError(f'Read failed: {exc}') from exc

        url = storage.url(saved_name)
        self.stdout.write(f'URL:      {url}')

        public_ok = True
        if not options['skip_public_check']:
            if url.startswith(('http://', 'https://')):
                public_ok = self._check_public_url(url)
            else:
                self.stdout.write(
                    'Public fetch skipped: local storage returns a relative URL.'
                )
        else:
            self.stdout.write('Public fetch skipped (--skip-public-check).')

        self._cleanup(storage, saved_name, options['keep'])

        if not public_ok:
            raise CommandError(
                'The file could not be fetched from its public URL. Make sure '
                'the Supabase bucket is PUBLIC and the SUPABASE_PUBLIC_DOMAIN '
                'setting is correct.'
            )

        self.stdout.write(self.style.SUCCESS('Media storage looks healthy.'))

    def _check_public_url(self, url):
        request = Request(url, headers={'User-Agent': 'tagie-luck-storage-check'})
        try:
            with urlopen(request, timeout=15) as response:
                status = getattr(response, 'status', 200)
        except HTTPError as exc:
            self.stderr.write(self.style.ERROR(f'Public fetch failed: HTTP {exc.code}'))
            return False
        except (URLError, OSError) as exc:
            self.stderr.write(self.style.ERROR(f'Public fetch failed: {exc}'))
            return False

        if 200 <= status < 300:
            self.stdout.write(self.style.SUCCESS(f'Public fetch OK: HTTP {status}'))
            return True

        self.stderr.write(self.style.ERROR(f'Public fetch failed: HTTP {status}'))
        return False

    def _cleanup(self, storage, name, keep):
        if keep:
            self.stdout.write(f'Kept test file: {name}')
            return
        try:
            storage.delete(name)
            self.stdout.write('Deleted test file')
        except Exception as exc:  # pragma: no cover - depends on backend
            self.stderr.write(self.style.WARNING(f'Could not delete {name}: {exc}'))
