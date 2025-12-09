from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Marcacao, NotificacaoSistema
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=Marcacao)
def marcacao_saved(sender, instance, created, **kwargs):
    """Sinal para lidar com salvamento de marcações"""
    try:
        if created:
            # Log da criação
            logger.info(f"Nova marcação criada via admin: {instance.codigo}")
            
            # Cria notificação no sistema
            if instance.criado_por:  # Use criado_por em vez de usuario
                NotificacaoSistema.objects.create(
                    usuario=instance.criado_por,
                    tipo='success',
                    titulo='Nova marcação criada',
                    mensagem=f'Marcacão {instance.codigo} para {instance.cliente.nome} foi criada via Admin.',
                )
                logger.info(f"Notificação criada para usuário {instance.criado_por.username}")
            else:
                # Se não houver criado_por (admin pode criar sem usuário)
                admin_user = User.objects.filter(is_superuser=True).first()
                if admin_user:
                    NotificacaoSistema.objects.create(
                        usuario=admin_user,
                        tipo='success',
                        titulo='Nova marcação criada',
                        mensagem=f'Marcacão {instance.codigo} para {instance.cliente.nome} foi criada via Admin.',
                    )
    except Exception as e:
        logger.error(f"Erro no signal de marcação: {e}")