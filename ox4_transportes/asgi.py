import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import sistema.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ox4_transportes.settings')

# Aplica o middleware de autenticação apenas se necessário
application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(  # Remove AllowedHostsOriginValidator temporariamente
        URLRouter(
            sistema.routing.websocket_urlpatterns
        )
    ),
})