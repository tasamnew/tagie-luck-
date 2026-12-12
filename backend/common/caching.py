"""Short-lived caching for public, read-only API responses.

The site is read-heavy and public visitors all see the same campaign list,
categories and winners. Caching those responses for a few seconds removes the
repeated database work (and hides the network latency to Supabase for repeat
visitors) without serving stale data for long.

Only anonymous GET requests are cached. Logged-in users (admins) always hit the
database so dashboards stay current. A version key is bumped whenever a
relevant model is saved or deleted, so new content appears immediately in the
process that handled the write; other gunicorn workers refresh after the TTL.
"""
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from rest_framework.response import Response

CACHE_NAMESPACE = 'public'
DEFAULT_CACHE_TIMEOUT = 30


def _version_key():
    return f'{CACHE_NAMESPACE}:version'


def _current_version():
    return cache.get(_version_key(), 0)


def get_public_cache(key):
    return cache.get(f'{CACHE_NAMESPACE}:{_current_version()}:{key}')


def set_public_cache(key, value, timeout=DEFAULT_CACHE_TIMEOUT):
    cache.set(f'{CACHE_NAMESPACE}:{_current_version()}:{key}', value, timeout)


def bump_public_cache_version(*args, **kwargs):
    """Invalidate every cached public response (cheap: only writes bump it)."""
    key = _version_key()
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, None)


def cache_key_for_request(prefix, request):
    host = request.get_host()
    query = request.META.get('QUERY_STRING', '')
    return f'{prefix}:{host}:{request.path}?{query}'


class AnonymousListCacheMixin:
    """Cache `list` responses for anonymous GET requests.

    Set ``cache_prefix`` on the view (e.g. ``campaigns``). Authenticated users
    bypass the cache entirely.
    """

    cache_prefix = None
    cache_timeout = DEFAULT_CACHE_TIMEOUT

    def list(self, request, *args, **kwargs):
        user = getattr(request, 'user', None)
        if (
            not self.cache_prefix
            or request.method != 'GET'
            or (user is not None and user.is_authenticated)
        ):
            return super().list(request, *args, **kwargs)

        key = cache_key_for_request(self.cache_prefix, request)
        cached = get_public_cache(key)
        if cached is not None:
            return Response(cached['data'], status=cached['status'])

        response = super().list(request, *args, **kwargs)
        if response.status_code == 200:
            set_public_cache(
                key,
                {'data': response.data, 'status': response.status_code},
                self.cache_timeout,
            )
        return response


def connect_public_cache_invalidation(*models):
    """Connect save/delete signals for ``models`` to cache invalidation."""
    for model in models:
        label = model._meta.label_lower
        post_save.connect(
            bump_public_cache_version,
            sender=model,
            dispatch_uid=f'public-cache-save-{label}',
            weak=False,
        )
        post_delete.connect(
            bump_public_cache_version,
            sender=model,
            dispatch_uid=f'public-cache-delete-{label}',
            weak=False,
        )
