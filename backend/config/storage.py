"""Media storage backends for TAGIE LUCK.

Two backends are supported and can be combined:

* ``SupabaseMediaStorage`` - S3-compatible object storage on Supabase's free
  tier. Files live outside Render, so they survive redeploys and restarts.
* ``DualMediaStorage`` - write-through storage that saves every upload to
  Supabase *and* the Render persistent disk. Public URLs always point at
  Supabase; the local disk copy is a mirror used for recovery/fallback reads.
"""

from __future__ import annotations

import logging

from django.core.files.storage import Storage, storages
from storages.backends.s3 import S3Storage

logger = logging.getLogger(__name__)


class SupabaseMediaStorage(S3Storage):
    """django-storages S3 backend pointed at Supabase Storage.

    Supabase exposes an S3-compatible gateway at ``/storage/v1/s3``. The
    endpoint, credentials and public URL are supplied through
    ``STORAGES['supabase']['OPTIONS']`` in ``config.settings``, populated from
    the ``SUPABASE_*`` environment variables.
    """


class DualMediaStorage(Storage):
    """Save uploads to two storages and read from the primary with fallback.

    ``primary`` is the Supabase bucket and is used for all public URLs.
    ``secondary`` is the Render persistent disk and keeps a redundant copy.
    Reads try the primary first and fall back to the local mirror when the
    object is missing or the primary is temporarily unavailable.
    """

    def __init__(self, primary_alias='supabase', secondary_alias='localdisk'):
        self.primary_alias = primary_alias
        self.secondary_alias = secondary_alias

    @property
    def primary(self):
        return storages[self.primary_alias]

    @property
    def secondary(self):
        return storages[self.secondary_alias]

    # -- writes ---------------------------------------------------------
    def _save(self, name, content):
        name = self.primary.get_available_name(name)

        content.seek(0)
        saved_name = self.primary._save(name, content)

        try:
            content.seek(0)
            self.secondary._save(saved_name, content)
        except Exception:
            logger.exception(
                'Local media mirror failed for %s; the file only exists in %s.',
                saved_name,
                self.primary_alias,
            )
        return saved_name

    # -- reads ----------------------------------------------------------
    def _open(self, name, mode='rb'):
        try:
            return self.primary._open(name, mode)
        except Exception:
            logger.warning(
                'Primary media storage could not open %s; trying the local mirror.',
                name,
            )
            return self.secondary._open(name, mode)

    def exists(self, name):
        try:
            if self.primary.exists(name):
                return True
        except Exception:
            logger.warning('Primary media storage exists() failed for %s.', name)
        try:
            return self.secondary.exists(name)
        except Exception:
            return False

    def url(self, name):
        try:
            return self.primary.url(name)
        except Exception:
            logger.warning(
                'Primary media storage url() failed for %s; using the local URL.',
                name,
            )
            return self.secondary.url(name)

    def size(self, name):
        try:
            return self.primary.size(name)
        except Exception:
            return self.secondary.size(name)

    def get_modified_time(self, name):
        try:
            return self.primary.get_modified_time(name)
        except Exception:
            return self.secondary.get_modified_time(name)

    def listdir(self, path):
        try:
            return self.primary.listdir(path)
        except Exception:
            return self.secondary.listdir(path)

    def delete(self, name):
        failures = []
        for label, storage in (
            ('primary', self.primary),
            ('secondary', self.secondary),
        ):
            try:
                storage.delete(name)
            except Exception as exc:
                failures.append((label, exc))
                logger.warning(
                    'Failed to delete %s from the %s media storage: %s',
                    name,
                    label,
                    exc,
                )
        # Only raise when *both* backends failed; a single failure is logged.
        if len(failures) == 2:
            raise failures[0][1]
