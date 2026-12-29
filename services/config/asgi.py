"""
ASGI config for GatePass — HTTP + WebSocket (Django Channels).
"""

import os

from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

django_asgi_app = get_asgi_application()

from django.conf import settings

from apps.notifications.auth import JwtAuthMiddlewareStack
from apps.notifications.routing import websocket_urlpatterns

http_application = django_asgi_app
if settings.DEBUG:
    # Daphne does not serve static files the way `runserver` does.
    from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler

    http_application = ASGIStaticFilesHandler(django_asgi_app)

application = ProtocolTypeRouter(
    {
        "http": http_application,
        "websocket": JwtAuthMiddlewareStack(URLRouter(websocket_urlpatterns)),
    }
)
