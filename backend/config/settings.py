
from pathlib import Path
import os
from datetime import timedelta
from urllib.parse import urlparse
from dotenv import load_dotenv
import dj_database_url
from django.core.exceptions import ImproperlyConfigured

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables BEFORE database configuration
load_dotenv(BASE_DIR / '.env', override=True)

# Security settings
SECRET_KEY = os.environ.get('SECRET_KEY') or os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-dev-only-change-me-please-use-a-long-random-secret-key-32b-min',
)

DEBUG = os.environ.get('DEBUG', 'False') == 'True'

if not DEBUG and SECRET_KEY.startswith('django-insecure-dev-only'):
    raise ValueError(
        'SECRET_KEY must be set to a strong secret in production.'
    )

_ALLOWED_HOSTS = ['localhost', '127.0.0.1', '.onrender.com']
_ALLOWED_HOSTS += [
    h.strip()
    for h in os.environ.get('ALLOWED_HOSTS', '').split(',')
    if h.strip()
]
ALLOWED_HOSTS = list(dict.fromkeys(_ALLOWED_HOSTS))

# Database configuration
# Supabase DATABASE_URL takes priority.
# Otherwise, use legacy PostgreSQL settings or SQLite.

DATABASE_URL = os.getenv('DATABASE_URL')

# Reuse database connections between requests. Opening a fresh TLS connection
# to Supabase on every request is slow (several round trips) and was the main
# reason API responses took seconds.
DB_CONN_MAX_AGE = int(os.getenv('DB_CONN_MAX_AGE', '600'))

if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=DB_CONN_MAX_AGE,
            ssl_require=True,
        )
    }
    DATABASES['default']['CONN_HEALTH_CHECKS'] = True

elif os.getenv('DB_ENGINE', 'sqlite').lower() == 'postgres':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('DB_NAME', 'tagie_luck'),
            'USER': os.getenv('DB_USER', 'postgres'),
            'PASSWORD': os.getenv('DB_PASSWORD', 'postgres'),
            'HOST': os.getenv('DB_HOST', 'localhost'),
            'PORT': os.getenv('DB_PORT', '5432'),
            'CONN_MAX_AGE': DB_CONN_MAX_AGE,
            'CONN_HEALTH_CHECKS': True,
            'OPTIONS': {
                'sslmode': 'require',
            },
        }
    }

else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'drf_spectacular',

    # Local
    'apps.accounts',
    'apps.products',
    'apps.campaigns',
    'apps.tickets',
    'apps.payments',
    'apps.draws',
    'apps.notifications',
    'apps.support',
    'apps.compliance',
    'apps.auditlog',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.auditlog.middleware.AuditLogMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8}
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'
    },
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Addis_Ababa'
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_ROOT.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Media files (user uploads)
#
# Supported backends:
#   * Supabase Storage - S3-compatible object storage on Supabase's free tier.
#     Uploads live outside Render, so they survive redeploys/restarts.
#   * Local disk - the Render persistent disk mounted at MEDIA_ROOT.
#
# MEDIA_STORAGE_BACKEND controls which backend is used:
#   auto     -> Supabase when configured, otherwise local disk (default)
#   supabase -> Supabase only
#   dual     -> Supabase primary + Render disk mirror (both are used)
#   local    -> local disk only
# ---------------------------------------------------------------------------
MEDIA_STORAGE_BACKEND = os.getenv(
    'MEDIA_STORAGE_BACKEND', 'auto'
).strip().lower()

if MEDIA_STORAGE_BACKEND not in {'auto', 'supabase', 'dual', 'local'}:
    raise ImproperlyConfigured(
        'MEDIA_STORAGE_BACKEND must be one of: auto, supabase, dual, local.'
    )

MEDIA_ROOT = Path(os.getenv('MEDIA_ROOT') or (BASE_DIR / 'media'))
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
MEDIA_URL = '/media/'

SUPABASE_URL = os.getenv('SUPABASE_URL', '').strip().rstrip('/')
SUPABASE_S3_BUCKET = os.getenv('SUPABASE_S3_BUCKET', 'media').strip()
SUPABASE_S3_REGION = os.getenv('SUPABASE_S3_REGION', 'eu-west-2').strip()
SUPABASE_S3_ACCESS_KEY = os.getenv('SUPABASE_S3_ACCESS_KEY', '').strip()
SUPABASE_S3_SECRET_KEY = os.getenv('SUPABASE_S3_SECRET_KEY', '').strip()
SUPABASE_S3_ENDPOINT = os.getenv(
    'SUPABASE_S3_ENDPOINT', ''
).strip().rstrip('/')
if not SUPABASE_S3_ENDPOINT and SUPABASE_URL:
    SUPABASE_S3_ENDPOINT = f'{SUPABASE_URL}/storage/v1/s3'
SUPABASE_STORAGE_PREFIX = os.getenv(
    'SUPABASE_STORAGE_PREFIX', ''
).strip().strip('/')

_supabase_configured = all(
    [
        SUPABASE_S3_ENDPOINT,
        SUPABASE_S3_BUCKET,
        SUPABASE_S3_ACCESS_KEY,
        SUPABASE_S3_SECRET_KEY,
    ]
)

if MEDIA_STORAGE_BACKEND == 'auto':
    MEDIA_STORAGE_BACKEND = 'supabase' if _supabase_configured else 'local'

if MEDIA_STORAGE_BACKEND in {'supabase', 'dual'} and not _supabase_configured:
    raise ImproperlyConfigured(
        'Supabase media storage is enabled but not configured. Set '
        'SUPABASE_URL, SUPABASE_S3_BUCKET, SUPABASE_S3_ACCESS_KEY and '
        'SUPABASE_S3_SECRET_KEY (or set MEDIA_STORAGE_BACKEND=local).'
    )


def _media_boto_config():
    """botocore config tuned for the Supabase S3 gateway."""
    from botocore.config import Config as BotoConfig

    options = {
        'signature_version': 's3v4',
        's3': {'addressing_style': 'path'},
    }
    try:
        # Newer botocore adds flexible checksums that Supabase's S3 gateway
        # does not understand; only send them when the API requires it.
        return BotoConfig(
            request_checksum_calculation='when_required',
            response_checksum_validation='when_required',
            **options,
        )
    except TypeError:  # pragma: no cover - very old botocore
        return BotoConfig(**options)


# Public URL domain used by django-storages when building image URLs
# (e.g. "project.supabase.co/storage/v1/object/public/media").
# django-storages already prefixes object names with ``location``, so the
# storage's custom_domain must NOT include SUPABASE_STORAGE_PREFIX - otherwise
# URLs end up with the prefix twice.
_supabase_public_base = ''
_supabase_public_domain = ''
if _supabase_configured:
    _public_domain = os.getenv('SUPABASE_PUBLIC_DOMAIN', '').strip()
    if _public_domain:
        _public_domain = _public_domain.split('://', 1)[-1].strip('/')
    else:
        _public_domain = (
            f'{urlparse(SUPABASE_S3_ENDPOINT).netloc}'
            f'/storage/v1/object/public/{SUPABASE_S3_BUCKET}'
        )
    _supabase_public_base = _public_domain
    if SUPABASE_STORAGE_PREFIX:
        _public_domain = f'{_supabase_public_base}/{SUPABASE_STORAGE_PREFIX}'
    _supabase_public_domain = _public_domain

_local_media_storage = {
    'BACKEND': 'django.core.files.storage.FileSystemStorage',
    'OPTIONS': {
        'location': str(MEDIA_ROOT),
        'base_url': MEDIA_URL,
    },
}

_supabase_media_storage = {
    'BACKEND': 'config.storage.SupabaseMediaStorage',
    'OPTIONS': {
        'bucket_name': SUPABASE_S3_BUCKET,
        'access_key': SUPABASE_S3_ACCESS_KEY or None,
        'secret_key': SUPABASE_S3_SECRET_KEY or None,
        'endpoint_url': SUPABASE_S3_ENDPOINT,
        'region_name': SUPABASE_S3_REGION or None,
        'custom_domain': _supabase_public_base or None,
        'location': SUPABASE_STORAGE_PREFIX,
        'querystring_auth': False,  # bucket is public -> plain public URLs
        'file_overwrite': False,
        'default_acl': None,  # Supabase rejects ACL headers
        'addressing_style': 'path',
        'signature_version': 's3v4',
        'client_config': _media_boto_config(),
        'object_parameters': {
            'CacheControl': 'public, max-age=31536000, immutable',
        },
    },
}

STORAGES = {
    'default': _local_media_storage,
    'staticfiles': {
        'BACKEND': (
            'whitenoise.storage.CompressedManifestStaticFilesStorage'
        ),
    },
    'localdisk': _local_media_storage,
}

if MEDIA_STORAGE_BACKEND in {'supabase', 'dual'}:
    STORAGES['supabase'] = _supabase_media_storage
    if MEDIA_STORAGE_BACKEND == 'supabase':
        STORAGES['default'] = _supabase_media_storage
    else:
        STORAGES['default'] = {
            'BACKEND': 'config.storage.DualMediaStorage',
            'OPTIONS': {
                'primary_alias': 'supabase',
                'secondary_alias': 'localdisk',
            },
        }
    MEDIA_URL = f'https://{_supabase_public_domain}/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_USER_MODEL = 'accounts.User'

# Short-lived in-process cache for public read-only endpoints (campaign list,
# categories, winners). This keeps repeat visits fast without needing an extra
# paid service. Each gunicorn worker keeps its own copy.
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'tagie-luck-locmem',
        'TIMEOUT': int(os.getenv('PUBLIC_CACHE_TIMEOUT', '60')),
        'OPTIONS': {'MAX_ENTRIES': 2000},
    }
}

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'common.pagination.StandardPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': os.getenv('THROTTLE_ANON', '60/min'),
        'user': os.getenv('THROTTLE_USER', '120/min'),
        'auth': os.getenv('THROTTLE_AUTH', '10/min'),
    },
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(
        minutes=int(os.getenv('JWT_ACCESS_MINUTES', '30'))
    ),
    'REFRESH_TOKEN_LIFETIME': timedelta(
        days=int(os.getenv('JWT_REFRESH_DAYS', '7'))
    ),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

_DEPLOYED_ORIGINS = [
    'https://tagie-luck.web.app',
    'https://tagie-luck.firebaseapp.com',
]

def _origins(env_var, defaults):
    extra = [
        origin.strip()
        for origin in os.environ.get(env_var, '').split(',')
        if origin.strip()
    ]
    return list(dict.fromkeys(defaults + extra))

CORS_ALLOWED_ORIGINS = _origins(
    'CORS_ALLOWED_ORIGINS',
    [
        'http://localhost:5173',
        'http://127.0.0.1:5173',
        *_DEPLOYED_ORIGINS,
    ],
)
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = _origins(
    'CSRF_TRUSTED_ORIGINS',
    [
        'http://localhost:5173',
        'http://127.0.0.1:5173',
        *_DEPLOYED_ORIGINS,
    ],
)

# Security hardening
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

if not DEBUG:
    SECURE_SSL_REDIRECT = (
        os.getenv('SECURE_SSL_REDIRECT', 'True').lower() == 'true'
    )
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(
        os.getenv('SECURE_HSTS_SECONDS', '31536000')
    )
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# Email
EMAIL_BACKEND = os.getenv(
    'EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend'
)

DEFAULT_FROM_EMAIL = os.getenv(
    'DEFAULT_FROM_EMAIL',
    'TAGIE LUCK <noreply@tagieluck.local>'
)

# Payment provider settings
PAYMENT_SANDBOX = os.getenv(
    'PAYMENT_SANDBOX', 'True'
).lower() == 'true'

TELEBIRR_CONFIG = {
    'enabled': os.getenv('TELEBIRR_ENABLED', 'false').lower() == 'true',
    'app_id': os.getenv('TELEBIRR_APP_ID', ''),
    'app_key': os.getenv('TELEBIRR_APP_KEY', ''),
    'public_key': os.getenv('TELEBIRR_PUBLIC_KEY', ''),
    'notify_url': os.getenv('TELEBIRR_NOTIFY_URL', ''),
    'sandbox': PAYMENT_SANDBOX,
}

CBE_BIRR_CONFIG = {
    'enabled': os.getenv('CBE_BIRR_ENABLED', 'false').lower() == 'true',
    'merchant_id': os.getenv('CBE_BIRR_MERCHANT_ID', ''),
    'api_key': os.getenv('CBE_BIRR_API_KEY', ''),
    'notify_url': os.getenv('CBE_BIRR_NOTIFY_URL', ''),
    'sandbox': PAYMENT_SANDBOX,
}

# Platform rules
PLATFORM_NAME = 'TAGIE LUCK'

DEMO_MODE = os.getenv('DEMO_MODE', 'True').lower() == 'true'

REQUIRE_LEGAL_AUTH_FOR_PAID_CAMPAIGNS = (
    os.getenv(
        'REQUIRE_LEGAL_AUTH_FOR_PAID_CAMPAIGNS', 'True'
    ).lower() == 'true'
)

MIN_PARTICIPATION_AGE = int(
    os.getenv('MIN_PARTICIPATION_AGE', '18')
)

SPECTACULAR_SETTINGS = {
    'TITLE': 'TAGIE LUCK API',
    'DESCRIPTION': 'API for the TAGIE LUCK prize platform.',
    'VERSION': '1.0.0',
}

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': os.getenv('LOG_LEVEL', 'INFO'),
    },
}
