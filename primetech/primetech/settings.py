
import os
import ssl
from pathlib import Path
from decouple import config
from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', 
                       cast=lambda v: [s.strip() for s in v.split(',')])

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)

# ── Site URL (used in email links) ──────────────────────────────
SITE_URL = config('SITE_URL', default='http://127.0.0.1:8000' if DEBUG else None)
if not SITE_URL:
    if DEBUG:
        SITE_URL = 'http://127.0.0.1:8000'
    else:
        raise ImproperlyConfigured('SITE_URL must be configured in non-debug environments.')

# Application definition

INSTALLED_APPS = [
    'staff',
    'website',
    'students',
    'accounts',
    'courses',
    'jazzmin',
    'notifications',
    'leaderboard',
    'rest_framework',
    'django_bootstrap5',
    'django_ckeditor_5',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

if DEBUG:
    # Add django_browser_reload only in DEBUG mode
    INSTALLED_APPS += ["django_browser_reload"]

INTERNAL_IPS = [
    "127.0.0.1",
]

# ── Custom user model ───────────────────────────────────────────
AUTH_USER_MODEL = 'accounts.User'

# ── Authentication settings ─────────────────────────────────────
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = 'accounts:login'

# ── REST Framework ──────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

if DEBUG:
    # Add django_browser_reload middleware only in DEBUG mode
    MIDDLEWARE += [
        "django_browser_reload.middleware.BrowserReloadMiddleware",
    ]

ROOT_URLCONF = 'primetech.urls'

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
                'notifications.context_processors.notification_count',
                'leaderboard.context_processors.gamification_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'primetech.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases
    
DATABASES = {
    'default': {
        'ENGINE': config('ENGINE', default='django.db.backends.sqlite3'),
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT'),
    }
}

# ── Redis cache configuration ─────────────────────────────────── 
UPSTASH_REDIS_URL = config('UPSTASH_REDIS_URL')

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": UPSTASH_REDIS_URL,
        "KEY_PREFIX": "dev",
        "TIMEOUT": 300,  # seconds
    }
}   

#=========Password validation
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


#===============Internationalization
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Africa/Nairobi'

USE_I18N = True

USE_TZ = True


#================ Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.0/howto/static-files/

STATIC_URL = 'static/'

STATICFILES_DIRS = [
    BASE_DIR / "static",    # global static files 
]

# This production code might break development mode, so we check whether we're in DEBUG mode
if not DEBUG:
    # Tell Django to copy static assets into a path called `staticfiles` (this is specific to Render)
    STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

    STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
    
# ── Media files (uploads) ───────────────────────────────────────
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'



#=================== Single SESSION_ENGINE definition (To switch in production)
SESSION_ENGINE = 'django.contrib.sessions.backends.db'


#EMAIL_BACKEND = "django.core.mail.backends.console.EmailBacked"
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@primetechfoundation.org')

# ----------------------Gmail SMTP settings
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_TIMEOUT = 60

# ── Celery configuration ────────────────────────────────────────
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default=UPSTASH_REDIS_URL)
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default=CELERY_BROKER_URL)
CELERY_BROKER_USE_SSL = {'ssl_cert_reqs': ssl.CERT_REQUIRED}
CELERY_REDIS_BACKEND_USE_SSL = {'ssl_cert_reqs': ssl.CERT_REQUIRED}
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# Run Celery tasks asynchronously in development when Redis is available.
CELERY_TASK_ALWAYS_EAGER = config('CELERY_TASK_ALWAYS_EAGER', default=False, cast=bool)
if not CELERY_TASK_ALWAYS_EAGER and not CELERY_BROKER_URL:
    raise ImproperlyConfigured('CELERY_BROKER_URL must be configured when CELERY_TASK_ALWAYS_EAGER is disabled.')
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_WORKER_POOL = config('CELERY_WORKER_POOL', default='solo')
CELERY_WORKER_CONCURRENCY = config('CELERY_WORKER_CONCURRENCY', default=1, cast=int)

from celery.schedules import crontab
CELERY_BEAT_SCHEDULE = {
    'reset_streaks_midnight': {
        'task': 'leaderboard.reset_streaks_midnight',
        'schedule': crontab(hour=0, minute=0),
    },
    'generate_daily_challenges': {
        'task': 'leaderboard.generate_daily_challenges',
        'schedule': crontab(hour=1, minute=0),
    },
    'award_top3_leaderboard_badges': {
        'task': 'leaderboard.award_top3_leaderboard_badges',
        'schedule': crontab(hour=2, minute=0),
    },
    'check_milestone_badges': {
        'task': 'leaderboard.check_milestone_badges',
        'schedule': crontab(hour=2, minute=30),
    },
}

# ── Default primary key field type ──────────────────────────────
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── Security hardening ──────────────────────────────────────────
X_FRAME_OPTIONS = 'DENY'
# CSRF_COOKIE_HTTPONLY must be False so AJAX can read the token
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# Production-only security settings — auto-enabled when DEBUG=False
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

# ── Logging ─────────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'notifications': {
            'handlers': ['console'],
            'level': 'INFO',
        },
        'accounts': {
            'handlers': ['console'],
            'level': 'INFO',
        },
    },
}

#DJANGO ADMIN JAZZMIN SETTINGS
JAZZMIN_SETTINGS = {
    "site_title": "PrimeTech Admin",
    "site_header": "PrimeTech Admin",
    "site_brand": "PrimeTech Admin",
    "welcome_sign": "Welcome to primetech Admin",
    "copyright": "primetechfoundation.org",
    
    "icons": {
        "auth.User": "fas fa-user",
        "auth.Group": "fas fa-users",
    },
    "topmenu_links": [
        {"name": "Home", "url": "admin:index"},
        {"model": "auth.User"},
    ],
}

# ── CKEditor 5 configuration ────────────────────────────────────
CKEDITOR_5_CONFIGS = {
    'default': {
        'toolbar': [
            'heading', '|',
            'bold', 'italic', 'underline', 'strikethrough', '|',
            'bulletedList', 'numberedList', '|',
            'link', 'blockQuote', 'insertTable', '|',
            'imageUpload', 'mediaEmbed', '|',
            'undo', 'redo',
        ],
        'image': {
            'toolbar': ['imageTextAlternative', 'imageTitle', '|', 'imageStyle:full', 'imageStyle:side'],
        },
        'table': {
            'contentToolbar': ['tableColumn', 'tableRow', 'mergeTableCells'],
        },
        'height': 350,
        'width': '100%',
    },
    'course_full': {
        'toolbar': [
            'heading', '|',
            'bold', 'italic', 'underline', 'strikethrough', 'code', '|',
            'fontColor', 'fontBackgroundColor', 'highlight', '|',
            'bulletedList', 'numberedList', 'todoList', 'outdent', 'indent', '|',
            'link', 'blockQuote', 'insertTable', 'imageUpload', 'mediaEmbed', '|',
            'codeBlock', 'horizontalLine', 'sourceEditing', '|',
            'removeFormat', 'undo', 'redo',
        ],
        'image': {
            'toolbar': [
                'imageTextAlternative', 'toggleImageCaption', '|',
                'imageStyle:inline', 'imageStyle:block', 'imageStyle:side',
            ],
        },
        'table': {
            'contentToolbar': ['tableColumn', 'tableRow', 'mergeTableCells', 'tableProperties', 'tableCellProperties'],
        },
        'mediaEmbed': {
            'previewsInData': True,
        },
        'height': 420,
        'width': '100%',
    },
    'minimal': {
        'toolbar': ['bold', 'italic', 'underline', '|', 'bulletedList', 'numberedList', '|', 'link', 'blockQuote'],
        'height': 200,
        'width': '100%',
    },
}
# Upload path for CKEditor image uploads
CKEDITOR_5_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'
CKEDITOR_5_UPLOAD_PATH = 'ckeditor_uploads/'
CKEDITOR_5_UPLOAD_FILE_TYPES = ['jpeg', 'jpg', 'png', 'gif', 'bmp', 'webp', 'tiff']
