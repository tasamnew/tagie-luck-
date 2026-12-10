
from pathlib import Path
import os
from datetime import timedelta
from dotenv import load_dotenv
import dj_database_url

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

if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=0,
            ssl_require=True,
        )
    }

elif os.getenv('DB_ENGINE', 'sqlite').lower() == 'postgres':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('DB_NAME', 'tagie_luck'),
            'USER': os.getenv('DB_USER', 'postgres'),
            'PASSWORD': os.getenv('DB_PASSWORD', 'postgres'),
            'HOST': os.getenv('DB_HOST', 'localhost'),
            'PORT': os.getenv('DB_PORT', '5432'),
            'CONN_MAX_AGE': 0,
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

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_ROOT.mkdir(exist_ok=True)

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_USER_MODEL = 'accounts.User'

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
