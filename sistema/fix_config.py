# Crie o arquivo fix_config.py
@'
# fix_config.py - Corrige configurações do Django
import os
import re

print("=== CORRIGINDO CONFIGURAÇÕES DO SISTEMA OX4 ===")

# 1. Corrigir settings.py
settings_files = ['settings.py', 'sistema/settings.py']
for settings_file in settings_files:
    if os.path.exists(settings_file):
        print(f"Corrigindo {settings_file}...")
        with open(settings_file, 'r') as f:
            content = f.read()
        
        # Corrigir 'sistemachannels' para 'channels'
        if 'sistemachannels' in content:
            content = content.replace("'sistemachannels'", "'channels'")
            content = content.replace('"sistemachannels"', '"channels"')
            print("  ✅ 'sistemachannels' corrigido para 'channels'")
        
        # Corrigir 'sistema' no INSTALLED_APPS
        if "'sistema'" in content and "'channels'" not in content:
            content = content.replace("'sistema'", "'channels'")
            print("  ✅ 'sistema' corrigido para 'channels'")
        
        # Garantir que tenha sistema_app
        if "'sistema_app'" not in content:
            # Adiciona após corsheaders
            content = re.sub(
                r"('corsheaders',\s*)",
                r"\1\n    'sistema_app',",
                content
            )
            print("  ✅ 'sistema_app' adicionado ao INSTALLED_APPS")
        
        # Garantir CHANNEL_LAYERS configurado
        if 'CHANNEL_LAYERS' not in content:
            channels_config = '''
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [('172.17.148.54', 6379)],
        },
    },
}
'''
            # Adiciona antes do DATABASES ou no final
            content = re.sub(
                r'(DATABASES\s*=)',
                channels_config + '\n\n\1',
                content
            )
            print("  ✅ CHANNEL_LAYERS adicionado")
        
        with open(settings_file, 'w') as f:
            f.write(content)
        
        print(f"  ✅ {settings_file} corrigido com sucesso!")
        break
else:
    print("❌ Não encontrei settings.py")
    print("   Procurando em:", os.listdir('.'))

# 2. Verificar/criar asgi.py
asgi_files = ['asgi.py', 'sistema/asgi.py']
for asgi_file in asgi_files:
    if os.path.exists(asgi_file):
        print(f"\nVerificando {asgi_file}...")
        with open(asgi_file, 'r') as f:
            content = f.read()
        
        # Garantir que tenha django.setup()
        if 'django.setup()' not in content:
            lines = content.split('\n')
            new_lines = []
            for line in lines:
                new_lines.append(line)
                if 'DJANGO_SETTINGS_MODULE' in line and 'django.setup()' not in content:
                    new_lines.append('django.setup()')
            
            content = '\n'.join(new_lines)
            print("  ✅ django.setup() adicionado")
        
        with open(asgi_file, 'w') as f:
            f.write(content)
        break
else:
    print("\nCriando asgi.py básico...")
    asgi_content = '''
import os
import django
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application
from django.urls import path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema.settings')
django.setup()

# Importe seus consumers aqui
# from sistema_app import consumers

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter([
            # path("ws/dashboard/", consumers.DashboardConsumer.as_asgi()),
        ])
    ),
})
'''
    with open('asgi.py', 'w') as f:
        f.write(asgi_content)
    print("  ✅ asgi.py criado")

print("\n=== CORREÇÃO COMPLETA ===")
print("Execute: python manage.py runserver 8000")
'@ | Out-File -FilePath fix_config.py -Encoding UTF8

