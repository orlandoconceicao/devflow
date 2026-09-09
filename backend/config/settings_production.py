from django.core.exceptions import ImproperlyConfigured

from .settings import *


def required_setting(name):
    value = config(name, default="").strip()
    if not value:
        raise ImproperlyConfigured(f"{name} é obrigatório em produção.")
    return value


DEBUG = False
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000

if config("MEDIA_STORAGE_BACKEND", default="s3").strip().lower() != "s3":
    raise ImproperlyConfigured(
        "MEDIA_STORAGE_BACKEND=s3 é obrigatório em produção; o filesystem local não é persistente."
    )

AWS_STORAGE_BUCKET_NAME = required_setting("AWS_STORAGE_BUCKET_NAME")
AWS_S3_ACCESS_KEY_ID = required_setting("AWS_S3_ACCESS_KEY_ID")
AWS_S3_SECRET_ACCESS_KEY = required_setting("AWS_S3_SECRET_ACCESS_KEY")
AWS_S3_REGION_NAME = config("AWS_S3_REGION_NAME", default="").strip() or None
AWS_S3_ENDPOINT_URL = config("AWS_S3_ENDPOINT_URL", default="").strip() or None
AWS_S3_CUSTOM_DOMAIN = config("AWS_S3_CUSTOM_DOMAIN", default="").strip() or None
AWS_S3_ADDRESSING_STYLE = config("AWS_S3_ADDRESSING_STYLE", default="auto").strip()
AWS_DEFAULT_ACL = None
AWS_QUERYSTRING_AUTH = config("AWS_QUERYSTRING_AUTH", default=False, cast=bool)
AWS_S3_FILE_OVERWRITE = False
AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400"}

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": AWS_STORAGE_BUCKET_NAME,
            "access_key": AWS_S3_ACCESS_KEY_ID,
            "secret_key": AWS_S3_SECRET_ACCESS_KEY,
            "region_name": AWS_S3_REGION_NAME,
            "endpoint_url": AWS_S3_ENDPOINT_URL,
            "custom_domain": AWS_S3_CUSTOM_DOMAIN,
            "addressing_style": AWS_S3_ADDRESSING_STYLE,
            "default_acl": AWS_DEFAULT_ACL,
            "querystring_auth": AWS_QUERYSTRING_AUTH,
            "file_overwrite": AWS_S3_FILE_OVERWRITE,
            "object_parameters": AWS_S3_OBJECT_PARAMETERS,
        },
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
