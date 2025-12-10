# sistema/management/commands/processar_lembretes.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from sistema.models import LembreteAgendado, ConfiguracaoNotificacao
from sistema.views import enviar_notificacao_lembrete
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Processa lembretes agendados e os envia'
    
    def handle(self, *args, **options):
        self.stdout.write('Processando lembretes agendados...')
        
        # Lembretes que devem ser enviados agora
        lembretes = LembreteAgendado.objects.filter(
            data_hora_envio__lte=timezone.now(),
            enviado=False
        )
        
        total = lembretes.count()
        enviados = 0
        erros = 0
        
        for lembrete in lembretes:
            try:
                # Verifica se a notificação está ativa
                try:
                    config = ConfiguracaoNotificacao.objects.get(tipo=lembrete.tipo)
                    if not config.ativo:
                        lembrete.enviado = True
                        lembrete.resultado = 'Notificação desativada'
                        lembrete.save()
                        continue
                except ConfiguracaoNotificacao.DoesNotExist:
                    pass
                
                # Envia a notificação
                enviar_notificacao_lembrete(lembrete)
                
                lembrete.enviado = True
                lembrete.data_envio = timezone.now()
                lembrete.save()
                
                enviados += 1
                logger.info(f"Lembrete {lembrete.id} enviado para {lembrete.marcacao.codigo}")
                
            except Exception as e:
                erros += 1
                lembrete.resultado = f'Erro: {str(e)}'
                lembrete.save()
                logger.error(f"Erro ao processar lembrete {lembrete.id}: {e}")
        
        self.stdout.write(self.style.SUCCESS(f'Processamento concluído: {enviados} enviados, {erros} erros de {total} total'))