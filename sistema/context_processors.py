from .models import NotificacaoSistema

def notificacoes_context(request):
    if request.user.is_authenticated:
        notificacoes_count = NotificacaoSistema.objects.filter(
            usuario=request.user,
            lida=False
        ).count()
        
        return {
            'notificacoes_count': notificacoes_count,
        }
    return {}