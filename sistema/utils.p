import logging
from django.conf import settings

logger = logging.getLogger(__name__)

def enviar_sms_angola(numero, mensagem):
    """
    Função para enviar SMS em Angola
    Nota: Implemente de acordo com o seu provedor de SMS
    """
    # Exemplo usando Twilio (descomente se configurar)
    """
    if hasattr(settings, 'TWILIO_ACCOUNT_SID') and hasattr(settings, 'TWILIO_AUTH_TOKEN'):
        from twilio.rest import Client
        
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        # Formata o número para Angola
        if not numero.startswith('+'):
            if numero.startswith('244'):
                numero = '+' + numero
            else:
                numero = '+244' + numero.lstrip('0')
        
        try:
            message = client.messages.create(
                body=mensagem,
                from_=settings.TWILIO_PHONE_NUMBER,
                to=numero
            )
            logger.info(f"SMS enviado para {numero}: SID={message.sid}")
            return True
        except Exception as e:
            logger.error(f"Erro ao enviar SMS para {numero}: {e}")
    """
    
    # Para testes, apenas loga
    logger.info(f"[SMS SIMULADO] Para: {numero}")
    logger.info(f"[SMS SIMULADO] Mensagem: {mensagem}")
    
    return True