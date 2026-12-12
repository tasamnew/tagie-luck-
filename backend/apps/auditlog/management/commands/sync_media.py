"""Backfill Supabase Storage from the local Render disk mirror."""

from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.files.storage import storages
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        'Upload files from the local media mirror (MEDIA_ROOT) to Supabase '
        'Storage when they are missing there. Use --dry-run to preview.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument(
            '--prefix',
            default='',
            help='Only sync files under this relative folder (e.g. products/).',
        )

    def handle(self, *args, **options):
        if 'supabase' not in settings.STORAGES:
            raise CommandError(
                'Supabase is not configured. Set SUPABASE_URL, '
                'SUPABASE_S3_BUCKET, SUPABASE_S3_ACCESS_KEY and '
                'SUPABASE_S3_SECRET_KEY first.'
            )

        storage = storages['supabase']
        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.exists():
            raise CommandError(f'Local media directory not found: {media_root}')

        prefix = options['prefix'].strip('/')
        dry_run = options['dry_run']

        uploaded = skipped = failed = 0
        for path in media_root.rglob('*'):
            if not path.is_file():
                continue
            key = path.relative_to(media_root).as_posix()
            if prefix and not key.startswith(f'{prefix}/') and key != prefix:
                continue

            try:
                if storage.exists(key):
                    skipped += 1
                    continue
            except Exception as exc:
                self.stderr.write(self.style.WARNING(f'Skip {key}: {exc}'))
                failed += 1
                continue

            if dry_run:
                self.stdout.write(f'Would upload {key}')
                uploaded += 1
                continue

            try:
                with path.open('rb') as handle:
                    storage.save(key, File(handle))
                uploaded += 1
                self.stdout.write(self.style.SUCCESS(f'Uploaded {key}'))
            except Exception as exc:
                failed += 1
                self.stderr.write(self.style.ERROR(f'Failed {key}: {exc}'))

        self.stdout.write('')
        self.stdout.write(
            f'Uploaded: {uploaded}  Skipped (already present): {skipped}  '
            f'Failed: {failed}'
        )
        if failed:
            raise CommandError(f'{failed} file(s) could not be synced.')
