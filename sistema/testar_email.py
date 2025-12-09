#!/usr/bin/env python
import os
import django
import logging

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sua_app.settings')
django.setup()

from sistema.models import Cliente, Marcacao, TipoServico
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

# Configurar logging
logging.basicConfig(level=logging.INFO)

print("=" * 50)
print("TESTANDO NOTIFICAÇÕES POR EMAIL")
print("=" * 50)

# 1. Testar criação de cliente
print("\n1. Criando cliente de teste...")
cliente = Cliente.objects.create(
    nome="Carlos Muquissi",
    telefone="+244923908353",
    email="muquissicarlos@gmail.com",
    tipo="vip"
)
print(f"✅ Cliente criado: {cliente.nome}")
print(f"   Código: {cliente.codigo}")
print(f"   Email: {cliente.email}")

# 2. Testar criação de marcação
print("\n2. Criando marcação de teste...")
tipo_servico, created = TipoServico.objects.get_or_create(
    nome="Transporte Urbano",
    defaults={'preco_base': 50.00, 'duracao_estimada': 1}
)

usuario = User.objects.filter(is_superuser=True).first()
if not usuario:
    print("⚠️ Crie um superusuário primeiro: python manage.py createsuperuser")
    exit()

marcacao = Marcacao.objects.create(
    cliente=cliente,
    tipo_servico=tipo_servico,
    data_marcacao=timezone.now().date() + timedelta(days=2),
    hora_marcacao=timezone.now().time().replace(hour=9, minute=0),
    origem="Rua da Esperança, 123",
    destino="Avenida da Liberdade, 456",
    valor=75.00,
    observacoes="Teste de notificação",
    criado_por=usuario
)
print(f"✅ Marcação criada: {marcacao.codigo}")

# 3. Testar mudanças de status
print("\n3. Testando mudanças de status...")
status_para_testar = ['confirmado', 'em_andamento', 'concluido']

for status in status_para_testar:
    marcacao.status = status
    marcacao.save()
    print(f"✅ Status alterado para: {marcacao.get_status_display()}")

print("\n" + "=" * 50)
print("TESTE CONCLUÍDO!")
print("=" * 50)
print("\nVerifique:")
print("1. Os emails apareceram no console")
print("2. O arquivo debug.log para logs detalhados")
print("3. Se ADMIN_EMAIL está configurado no settings.py")
print("\nPara cliente real, configure:")
print("1. EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'")
print("2. Credenciais SMTP reais (Gmail, etc)")
print("3. ADMIN_EMAIL = 'seuemail@empresa.com'")