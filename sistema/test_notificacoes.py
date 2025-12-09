from django.core.management.base import BaseCommand
from django.conf import settings
from sistema.models import Cliente, Marcacao, TipoServico
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

class Command(BaseCommand):
    help = 'Testa o envio de notificações por email'
    
    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('=== TESTANDO NOTIFICAÇÕES ==='))
        
        # Verifica configurações
        self.stdout.write(f'EMAIL_HOST: {settings.EMAIL_HOST}')
        self.stdout.write(f'EMAIL_PORT: {settings.EMAIL_PORT}')
        self.stdout.write(f'EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}')
        self.stdout.write(f'DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}')
        self.stdout.write(f'ADMIN_EMAIL: {getattr(settings, "ADMIN_EMAIL", "Não configurado")}')
        
        # Testa criação de cliente
        self.stdout.write(self.style.WARNING('\n1. Testando criação de cliente...'))
        try:
            cliente = Cliente(
                nome='Cliente Teste Notificações',
                telefone='+244923908353',
                email='muquissicarlos@email.com',
                tipo='regular'
            )
            cliente.save()
            self.stdout.write(self.style.SUCCESS(f'Cliente criado: {cliente.nome}'))
            self.stdout.write(self.style.SUCCESS(f'Código: {cliente.codigo}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Erro ao criar cliente: {e}'))
        
        # Testa criação de marcação
        self.stdout.write(self.style.WARNING('\n2. Testando criação de marcação...'))
        try:
            # Cria tipo de serviço se não existir
            tipo_servico, created = TipoServico.objects.get_or_create(
                nome='Transporte Teste',
                defaults={
                    'preco_base': 100.00,
                    'duracao_estimada': 2
                }
            )
            
            # Busca usuário admin
            usuario = User.objects.filter(is_superuser=True).first()
            
            marcacao = Marcacao(
                cliente=cliente,
                tipo_servico=tipo_servico,
                data_marcacao=timezone.now().date() + timedelta(days=1),
                hora_marcacao=timezone.now().time().replace(hour=14, minute=0),
                origem='Local de Teste',
                destino='Destino de Teste',
                valor=150.00,
                observacoes='Marcação de teste para notificações',
                criado_por=usuario
            )
            marcacao.save()
            self.stdout.write(self.style.SUCCESS(f'Marção criada: {marcacao.codigo}'))
            
            # Testa mudança de status
            self.stdout.write(self.style.WARNING('\n3. Testando mudança de status...'))
            marcacao.status = 'confirmado'
            marcacao.save()
            self.stdout.write(self.style.SUCCESS(f'Status alterado para: {marcacao.get_status_display()}'))
            
            # Testa outros status
            marcacao.status = 'em_andamento'
            marcacao.save()
            self.stdout.write(self.style.SUCCESS(f'Status alterado para: {marcacao.get_status_display()}'))
            
            marcacao.status = 'concluido'
            marcacao.save()
            self.stdout.write(self.style.SUCCESS(f'Status alterado para: {marcacao.get_status_display()}'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Erro ao testar marcações: {e}'))
        
        self.stdout.write(self.style.SUCCESS('\n=== TESTE CONCLUÍDO ==='))
        self.stdout.write(self.style.SUCCESS('Verifique os emails enviados!'))
        self.stdout.write(self.style.SUCCESS('Verifique o arquivo sistema.log para logs detalhados'))