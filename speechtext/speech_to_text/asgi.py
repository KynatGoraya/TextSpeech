import os
import django

# Set up the settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'speech_to_text.settings')

# Important: Set up Django first, BEFORE importing anything from your app
django.setup()

# Only after setup
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application
from transcription.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(websocket_urlpatterns)
    ),
})
