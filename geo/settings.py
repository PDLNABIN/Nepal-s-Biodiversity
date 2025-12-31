from pathlib import Path
import os
SECRET_KEY = os.environ.get('SECRET_KEY', 'nabin')

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get('DJANGO_DEBUG', '1') == '1'

ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '').split() or []

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'myapp',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'geo.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'geo.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'geoserver'),
        'USER': os.environ.get('DB_USER', 'postgres'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'nabin'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5432'),
    }
}

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'geo-cache',
    }
}

GEOSERVER_CONFIG = {
    'base_url': os.environ.get('GEOSERVER_BASE_URL', 'http://localhost:8080/geoserver'),
    'username': os.environ.get('GEOSERVER_USERNAME', 'admin'),
    'password': os.environ.get('GEOSERVER_PASSWORD', 'geoserver'),
    'timeout': int(os.environ.get('GEOSERVER_TIMEOUT', '10')),
}

GBIF_CONFIG = {
    'base_url': os.environ.get('GBIF_BASE_URL', 'https://api.gbif.org/v1'),
    'timeout': int(os.environ.get('GBIF_TIMEOUT', '10')),
    'default_country': os.environ.get('GBIF_DEFAULT_COUNTRY', 'NP'),
    'default_taxon_key': os.environ.get('GBIF_DEFAULT_TAXON_KEY', '212'),
    'default_year_start': int(os.environ.get('GBIF_DEFAULT_YEAR_START', '2000')),
    'default_year_end': int(os.environ.get('GBIF_DEFAULT_YEAR_END', '2020')),
    'invasive_dataset_key': os.environ.get(
        'GBIF_INVASIVE_DATASET_KEY', '0cfa2578-5c4e-49ba-9f4d-ec44f968f71e'
    ),
}

POSTGIS_CONFIG = {
    'schema': os.environ.get('POSTGIS_SCHEMA', 'public'),
}

STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'myapp/static'),
]

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
