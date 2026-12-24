from functools import cache
from hashlib import sha256

from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag
@cache
def asset_url(name):
    """A changed file gets a new URL even while the CDN has the previous version."""
    version = sha256((settings.WHITENOISE_ROOT / name).read_bytes()).hexdigest()[:12]
    return f"/{name}?v={version}"
