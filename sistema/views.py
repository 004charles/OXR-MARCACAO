# sistema/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
import json
from calendar import monthcalendar
from django.views.decorators.http import require_POST

from .models import Cliente, Marcacao, TipoServico, NotificacaoSistema, HistoricoMarcacao, Pagamento
from .forms import LoginForm, ClienteForm, MarcacaoForm, TipoServicoForm



from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

def emit_marcacao_update(marcacao, action, user=None):
    """Emite evento de atualização de marcação via WebSocket"""
    channel_layer = get_channel_layer()
    
    if user:
        # Para usuário específico
        async_to_sync(channel_layer.group_send)(
            f"marcacoes_{user.id}",
            {
                'type': 'marcacao_updated',
                'data': {
                    'id': marcacao.id,
                    'codigo': marcacao.codigo,
                    'action': action,
                    'status': marcacao.status,
                    'data': marcacao.data_marcacao.strftime('%d/%m/%Y'),
                    'hora': marcacao.hora_marcacao.strftime('%H:%M'),
                    'cliente_nome': marcacao.cliente.nome,
                    'timestamp': timezone.now().isoformat(),
                }
            }
        )
        
        # Atualiza dashboard também
        async_to_sync(channel_layer.group_send)(
            f"dashboard_{user.id}",
            {
                'type': 'marcacao_updated',
                'data': {
                    'id': marcacao.id,
                    'action': action,
                    'status': marcacao.status,
                    'timestamp': timezone.now().isoformat(),
                }
            }
        )

def emit_cliente_update(cliente, action, user=None):
    """Emite evento de atualização de cliente via WebSocket"""
    channel_layer = get_channel_layer()
    
    if user:
        async_to_sync(channel_layer.group_send)(
            f"clientes_{user.id}",
            {
                'type': 'cliente_updated',
                'data': {
                    'id': cliente.id,
                    'nome': cliente.nome,
                    'action': action,
                    'timestamp': timezone.now().isoformat(),
                }
            }
        )
        
        async_to_sync(channel_layer.group_send)(
            f"dashboard_{user.id}",
            {
                'type': 'cliente_updated',
                'data': {
                    'id': cliente.id,
                    'action': action,
                    'timestamp': timezone.now().isoformat(),
                }
            }
        )

def emit_notificacao(notificacao, user):
    """Emite nova notificação via WebSocket"""
    channel_layer = get_channel_layer()
    
    async_to_sync(channel_layer.group_send)(
        f"notificacoes_{user.id}",
        {
            'type': 'notificacao_created',
            'data': {
                'id': notificacao.id,
                'tipo': notificacao.tipo,
                'titulo': notificacao.titulo,
                'mensagem': notificacao.mensagem,
                'timestamp': timezone.now().isoformat(),
            }
        }
    )

# ========== AUTENTICAÇÃO ==========
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = LoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            # Cria notificação de login
            NotificacaoSistema.objects.create(
                usuario=user,
                tipo='info',
                titulo='Login realizado',
                mensagem=f'Bem-vindo de volta, {user.username}!',
            )
            
            messages.success(request, 'Login realizado com sucesso!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Usuário ou senha incorretos.')
    else:
        form = LoginForm()
    
    return render(request, 'sistema/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Você saiu do sistema.')
    return redirect('login')

# ========== DASHBOARD ==========
@login_required
def dashboard(request):
    hoje = timezone.now().date()
    
    # Estatísticas
    total_clientes = Cliente.objects.count()
    total_marcacoes = Marcacao.objects.count()
    marcacoes_hoje_count = Marcacao.objects.filter(data_marcacao=hoje).count()
    
    # Marcacoes de hoje (QuerySet para o template)
    marcacoes_hoje = Marcacao.objects.filter(data_marcacao=hoje).select_related('cliente', 'tipo_servico').order_by('hora_marcacao')
    
    # Faturamento mensal
    mes_atual = timezone.now().month
    ano_atual = timezone.now().year
    faturamento_mensal = Marcacao.objects.filter(
        data_criacao__month=mes_atual,
        data_criacao__year=ano_atual,
        status='concluido'
    ).aggregate(Sum('valor'))['valor__sum'] or 0
    
    # Lista de clientes para o dropdown
    clientes_list = Cliente.objects.all()[:20]
    
    # Tipos de serviço
    tipos_servico = TipoServico.objects.filter(ativo=True)
    
    # Outras estatísticas
    faturamento_diario = Marcacao.objects.filter(
        data_criacao__date=hoje,
        status='concluido'
    ).aggregate(Sum('valor'))['valor__sum'] or 0
    
    cancelamentos_diarios = Marcacao.objects.filter(
        data_criacao__date=hoje,
        status='cancelado'
    ).count()
    
    total_marcacoes_mes = Marcacao.objects.filter(
        data_criacao__month=mes_atual,
        data_criacao__year=ano_atual
    ).count()
    
    novos_clientes_mes = Cliente.objects.filter(
        data_cadastro__month=mes_atual,
        data_cadastro__year=ano_atual
    ).count()
    
    confirmacoes_pendentes = Marcacao.objects.filter(status='pendente').count()
    
    # Notificações não lidas
    notificacoes_count = NotificacaoSistema.objects.filter(
        usuario=request.user,
        lida=False
    ).count()
    
    # Dados para os gráficos (adicionados)
    status_distribution = Marcacao.objects.values('status').annotate(
        total=Count('id')
    )
    
    context = {
        'total_clientes': total_clientes,
        'total_marcacoes': total_marcacoes,
        'marcacoes_hoje_count': marcacoes_hoje_count,
        'marcacoes_hoje': marcacoes_hoje,
        'faturamento_mensal': faturamento_mensal,
        'clientes_list': clientes_list,
        'tipos_servico': tipos_servico,
        'faturamento_diario': faturamento_diario,
        'cancelamentos_diarios': cancelamentos_diarios,
        'total_marcacoes_mes': total_marcacoes_mes,
        'novos_clientes_mes': novos_clientes_mes,
        'confirmacoes_pendentes': confirmacoes_pendentes,
        'notificacoes_count': notificacoes_count,
        'hoje': hoje,
        
        # Dados para os gráficos
        'status_distribution': status_distribution,
    }
    
    return render(request, 'base.html', context)

# ========== CLIENTES ==========
@login_required
def clientes_list(request):
    """Retorna lista de clientes em JSON para o modal"""
    query = request.GET.get('q', '')
    tipo = request.GET.get('tipo', '')
    
    clientes = Cliente.objects.all()
    
    if query:
        clientes = clientes.filter(
            Q(nome__icontains=query) |
            Q(telefone__icontains=query) |
            Q(email__icontains=query) |
            Q(bi_passaporte__icontains=query)
        )
    
    if tipo:
        clientes = clientes.filter(tipo=tipo)
    
    clientes_data = []
    for cliente in clientes:
        clientes_data.append({
            'id': cliente.id,
            'nome': cliente.nome,
            'telefone': cliente.telefone,
            'email': cliente.email,
            'tipo': cliente.get_tipo_display(),
            'tipo_raw': cliente.tipo,
            'endereco': cliente.endereco,
            'codigo': cliente.codigo,
        })
    
    return JsonResponse({'clientes': clientes_data})

@login_required
@require_POST
def cliente_create(request):
    """Cria novo cliente via AJAX"""
    form = ClienteForm(request.POST)
    if form.is_valid():
        cliente = form.save()
        
        # Cria notificação
        notificacao = NotificacaoSistema.objects.create(
            usuario=request.user,
            tipo='success',
            titulo='Novo cliente cadastrado',
            mensagem=f'Cliente {cliente.nome} foi cadastrado com sucesso.',
        )
        
        # Emite eventos
        emit_cliente_update(cliente, 'created', request.user)
        emit_notificacao(notificacao, request.user)
        
        return JsonResponse({
            'success': True,
            'message': 'Cliente cadastrado com sucesso!',
            'cliente': {
                'id': cliente.id,
                'nome': cliente.nome,
                'telefone': cliente.telefone,
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'errors': form.errors
        }, status=400)


@login_required
@require_POST
def cliente_edit(request, pk):
    """Edita cliente via AJAX"""
    cliente = get_object_or_404(Cliente, pk=pk)
    form = ClienteForm(request.POST, instance=cliente)
    
    if form.is_valid():
        form.save()
        return JsonResponse({
            'success': True,
            'message': 'Cliente atualizado com sucesso!',
            'cliente': {
                'id': cliente.id,
                'nome': cliente.nome,
                'telefone': cliente.telefone,
                'email': cliente.email,
                'tipo': cliente.get_tipo_display(),
                'tipo_raw': cliente.tipo,
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'errors': form.errors
        }, status=400)

@login_required
def cliente_detail(request, pk):
    """Retorna detalhes do cliente em JSON"""
    cliente = get_object_or_404(Cliente, pk=pk)
    marcacoes = cliente.marcacoes.all().order_by('-data_marcacao')
    
    marcacoes_data = []
    for marcacao in marcacoes:
        marcacoes_data.append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'data': marcacao.data_marcacao.strftime('%d/%m/%Y'),
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
            'valor': float(marcacao.valor),
            'origem': marcacao.origem,
            'destino': marcacao.destino,
        })
    
    return JsonResponse({
        'cliente': {
            'id': cliente.id,
            'nome': cliente.nome,
            'telefone': cliente.telefone,
            'email': cliente.email,
            'tipo': cliente.get_tipo_display(),
            'tipo_raw': cliente.tipo,
            'bi_passaporte': cliente.bi_passaporte,
            'endereco': cliente.endereco,
            'observacoes': cliente.observacoes,
            'data_cadastro': cliente.data_cadastro.strftime('%d/%m/%Y'),
            'codigo': cliente.codigo,
        },
        'marcacoes': marcacoes_data,
        'total_marcacoes': len(marcacoes_data)
    })

# ========== MARCAÇÕES ==========
@login_required
def marcacoes_list(request):
    """Retorna lista de marcações em JSON"""
    status = request.GET.get('status', '')
    data = request.GET.get('data', '')
    
    marcacoes = Marcacao.objects.all().select_related('cliente', 'tipo_servico')
    
    if status:
        marcacoes = marcacoes.filter(status=status)
    
    if data:
        try:
            data_obj = datetime.strptime(data, '%Y-%m-%d').date()
            marcacoes = marcacoes.filter(data_marcacao=data_obj)
        except:
            pass
    
    marcacoes_data = []
    for marcacao in marcacoes.order_by('-data_marcacao', '-hora_marcacao'):
        marcacoes_data.append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'cliente_id': marcacao.cliente.id,
            'cliente_nome': marcacao.cliente.nome,
            'cliente_telefone': marcacao.cliente.telefone,
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'servico_id': marcacao.tipo_servico.id if marcacao.tipo_servico else None,
            'data': marcacao.data_marcacao.strftime('%d/%m/%Y'),
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'origem': marcacao.origem,
            'destino': marcacao.destino,
            'valor': float(marcacao.valor),
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
            'observacoes': marcacao.observacoes,
            'data_criacao': marcacao.data_criacao.strftime('%d/%m/%Y %H:%M'),
        })
    
    return JsonResponse({'marcacoes': marcacoes_data})


# Adicione estas views ao seu views.py

@login_required
def api_servicos_json(request):
    """API que retorna serviços em formato JSON"""
    servicos = TipoServico.objects.filter(ativo=True)
    
    servicos_data = []
    for servico in servicos:
        servicos_data.append({
            'id': servico.id,
            'nome': servico.nome,
            'descricao': servico.descricao,
            'preco_base': float(servico.preco_base),
            'duracao_estimada': servico.duracao_estimada,
        })
    
    return JsonResponse({'servicos': servicos_data})

@login_required
def marcacoes_pendentes(request):
    """API para marcações pendentes"""
    pendentes = Marcacao.objects.filter(
        status='pendente'
    ).select_related('cliente', 'tipo_servico').order_by('data_marcacao', 'hora_marcacao')
    
    pendentes_data = []
    for marcacao in pendentes:
        pendentes_data.append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'cliente': marcacao.cliente.nome,
            'cliente_telefone': marcacao.cliente.telefone,
            'data': marcacao.data_marcacao.strftime('%d/%m/%Y'),
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'valor': float(marcacao.valor),
            'origem': marcacao.origem,
            'destino': marcacao.destino,
            'observacoes': marcacao.observacoes,
        })
    
    return JsonResponse({'pendentes': pendentes_data, 'total': len(pendentes_data)})

@login_required
@require_POST
def marcacao_create(request):
    """Cria nova marcação via AJAX"""
    form = MarcacaoForm(request.POST)
    if form.is_valid():
        marcacao = form.save(commit=False)
        marcacao.criado_por = request.user
        marcacao.save()
        
        # Cria histórico
        HistoricoMarcacao.objects.create(
            marcacao=marcacao,
            usuario=request.user,
            acao='Marcação criada',
            detalhes=f'Marcacão criada por {request.user.username}'
        )
        
        # Cria notificação
        notificacao = NotificacaoSistema.objects.create(
            usuario=request.user,
            tipo='success',
            titulo='Nova marcação criada',
            mensagem=f'Marcacão {marcacao.codigo} para {marcacao.cliente.nome} foi criada.',
        )
        
        # Emite eventos
        emit_marcacao_update(marcacao, 'created', request.user)
        emit_notificacao(notificacao, request.user)
        
        return JsonResponse({
            'success': True,
            'message': 'Marcação criada com sucesso!',
            'marcacao': {
                'id': marcacao.id,
                'codigo': marcacao.codigo,
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'errors': form.errors
        }, status=400)

@login_required
@require_POST
def marcacao_edit(request, pk):
    """Edita marcação via AJAX"""
    marcacao = get_object_or_404(Marcacao, pk=pk)
    form = MarcacaoForm(request.POST, instance=marcacao)
    
    if form.is_valid():
        form.save()
        
        # Cria histórico
        HistoricoMarcacao.objects.create(
            marcacao=marcacao,
            usuario=request.user,
            acao='Marcação editada',
            detalhes=f'Marcacão editada por {request.user.username}'
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Marcação atualizada com sucesso!',
            'marcacao': {
                'id': marcacao.id,
                'codigo': marcacao.codigo,
                'cliente_nome': marcacao.cliente.nome,
                'cliente_telefone': marcacao.cliente.telefone,
                'data': marcacao.data_marcacao.strftime('%d/%m/%Y'),
                'hora': marcacao.hora_marcacao.strftime('%H:%M'),
                'valor': float(marcacao.valor),
                'status': marcacao.status,
                'status_display': marcacao.get_status_display(),
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'errors': form.errors
        }, status=400)

@login_required
def marcacao_detail(request, pk):
    """Retorna detalhes da marcação em JSON"""
    marcacao = get_object_or_404(Marcacao, pk=pk)
    historico = marcacao.historico.all().order_by('-data_hora')
    pagamentos = marcacao.pagamentos.all().order_by('-data_criacao')
    
    historico_data = []
    for hist in historico:
        historico_data.append({
            'acao': hist.acao,
            'detalhes': hist.detalhes,
            'usuario': hist.usuario.username if hist.usuario else 'Sistema',
            'data_hora': hist.data_hora.strftime('%d/%m/%Y %H:%M'),
        })
    
    pagamentos_data = []
    for pagamento in pagamentos:
        pagamentos_data.append({
            'id': pagamento.id,
            'valor': float(pagamento.valor),
            'forma_pagamento': pagamento.forma_pagamento,
            'status': pagamento.status,
            'status_display': pagamento.get_status_display(),
            'data_pagamento': pagamento.data_pagamento.strftime('%d/%m/%Y') if pagamento.data_pagamento else '',
            'observacoes': pagamento.observacoes,
            'data_criacao': pagamento.data_criacao.strftime('%d/%m/%Y %H:%M'),
        })
    
    return JsonResponse({
        'marcacao': {
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'cliente_id': marcacao.cliente.id,
            'cliente_nome': marcacao.cliente.nome,
            'cliente_telefone': marcacao.cliente.telefone,
            'cliente_email': marcacao.cliente.email,
            'servico_id': marcacao.tipo_servico.id if marcacao.tipo_servico else None,
            'servico_nome': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'data': marcacao.data_marcacao.strftime('%Y-%m-%d'),
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'origem': marcacao.origem,
            'destino': marcacao.destino,
            'valor': float(marcacao.valor),
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
            'observacoes': marcacao.observacoes,
            'criado_por': marcacao.criado_por.username if marcacao.criado_por else '',
            'data_criacao': marcacao.data_criacao.strftime('%d/%m/%Y %H:%M'),
            'data_atualizacao': marcacao.data_atualizacao.strftime('%d/%m/%Y %H:%M'),
        },
        'historico': historico_data,
        'pagamentos': pagamentos_data,
        'total_pagamentos': len(pagamentos_data),
        'total_pago': sum(p.valor for p in pagamentos if p.status == 'pago'),
    })

@login_required
@require_POST
def marcacao_change_status(request, pk):
    """Altera status da marcação via AJAX"""
    marcacao = get_object_or_404(Marcacao, pk=pk)
    novo_status = request.POST.get('status')
    
    if novo_status in dict(Marcacao.STATUS_CHOICES):
        status_anterior = marcacao.status
        marcacao.status = novo_status
        marcacao.save()
        
        # Cria histórico
        HistoricoMarcacao.objects.create(
            marcacao=marcacao,
            usuario=request.user,
            acao='Status alterado',
            detalhes=f'Status alterado de {status_anterior} para {novo_status} por {request.user.username}'
        )
        
        # Cria notificação
        notificacao = NotificacaoSistema.objects.create(
            usuario=request.user,
            tipo='info',
            titulo='Status de marcação alterado',
            mensagem=f'Marcacão {marcacao.codigo} alterada de {status_anterior} para {novo_status}.',
        )
        
        # Emite eventos
        emit_marcacao_update(marcacao, 'status_changed', request.user)
        emit_notificacao(notificacao, request.user)
        
        return JsonResponse({
            'success': True,
            'message': f'Status alterado para {novo_status}!',
        })
    
    return JsonResponse({
        'success': False,
        'message': 'Status inválido!'
    }, status=400)

# ========== TIPOS DE SERVIÇO ==========
@login_required
def tipos_servico_list(request):
    """Retorna lista de tipos de serviço em JSON"""
    tipos = TipoServico.objects.filter(ativo=True)
    
    tipos_data = []
    for tipo in tipos:
        tipos_data.append({
            'id': tipo.id,
            'nome': tipo.nome,
            'descricao': tipo.descricao,
            'preco_base': float(tipo.preco_base),
            'duracao_estimada': tipo.duracao_estimada,
            'ativo': tipo.ativo,
        })
    
    return JsonResponse({'tipos': tipos_data})

@login_required
@require_POST
def tipo_servico_create(request):
    """Cria novo tipo de serviço via AJAX"""
    form = TipoServicoForm(request.POST)
    if form.is_valid():
        tipo = form.save()
        return JsonResponse({
            'success': True,
            'message': 'Tipo de serviço criado com sucesso!',
            'tipo': {
                'id': tipo.id,
                'nome': tipo.nome,
                'descricao': tipo.descricao,
                'preco_base': float(tipo.preco_base),
                'duracao_estimada': tipo.duracao_estimada,
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'errors': form.errors
        }, status=400)





# ========== NOTIFICAÇÕES ==========
@login_required
def notificacoes_list(request):
    """Retorna lista de notificações em JSON"""
    notificacoes = NotificacaoSistema.objects.filter(usuario=request.user).order_by('-data_criacao')
    
    # Marca como lida ao abrir
    notificacoes.filter(lida=False).update(lida=True)
    
    notificacoes_data = []
    for notificacao in notificacoes:
        notificacoes_data.append({
            'id': notificacao.id,
            'tipo': notificacao.tipo,
            'titulo': notificacao.titulo,
            'mensagem': notificacao.mensagem,
            'link': notificacao.link,
            'lida': notificacao.lida,
            'data_criacao': notificacao.data_criacao.strftime('%d/%m/%Y %H:%M'),
            'icone': {
                'info': 'info',
                'success': 'check_circle',
                'warning': 'warning',
                'danger': 'error'
            }.get(notificacao.tipo, 'info'),
            'cor': {
                'info': 'var(--azul)',
                'success': '#4caf50',
                'warning': '#ff9800',
                'danger': '#f44336'
            }.get(notificacao.tipo, 'var(--azul)'),
        })
    
    return JsonResponse({'notificacoes': notificacoes_data})

@login_required
@require_POST
def marcar_notificacao_lida(request, pk):
    """Marca notificação como lida via AJAX"""
    notificacao = get_object_or_404(NotificacaoSistema, pk=pk, usuario=request.user)
    notificacao.lida = True
    notificacao.save()
    
    return JsonResponse({'success': True})

@login_required
def notificacoes_count(request):
    """Retorna contagem de notificações não lidas"""
    count = NotificacaoSistema.objects.filter(usuario=request.user, lida=False).count()
    return JsonResponse({'count': count})

# ========== RELATÓRIOS ==========
@login_required
def relatorios(request):
    """Retorna dados para relatórios"""
    periodo = request.GET.get('periodo', 'mensal')
    
    hoje = timezone.now().date()
    
    if periodo == 'diario':
        data_inicio = hoje
        data_fim = hoje
        titulo = 'Relatório Diário'
    elif periodo == 'semanal':
        data_inicio = hoje - timedelta(days=hoje.weekday())
        data_fim = data_inicio + timedelta(days=6)
        titulo = 'Relatório Semanal'
    else:  # mensal
        data_inicio = hoje.replace(day=1)
        # Último dia do mês
        if data_inicio.month == 12:
            data_fim = data_inicio.replace(year=data_inicio.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            data_fim = data_inicio.replace(month=data_inicio.month + 1, day=1) - timedelta(days=1)
        titulo = 'Relatório Mensal'
    
    # Dados das marcações
    marcacoes = Marcacao.objects.filter(
        data_criacao__date__range=[data_inicio, data_fim]
    )
    
    # Estatísticas
    total_marcacoes = marcacoes.count()
    faturamento_total = marcacoes.filter(status='concluido').aggregate(Sum('valor'))['valor__sum'] or 0
    
    # Marcacoes por status
    marcacoes_por_status = list(marcacoes.values('status').annotate(
        total=Count('id'),
        valor_total=Sum('valor')
    ))
    
    # Marcacoes por tipo de serviço
    marcacoes_por_servico = list(marcacoes.values('tipo_servico__nome').annotate(
        total=Count('id'),
        valor_total=Sum('valor')
    ))
    
    # Detalhes das marcações
    marcacoes_detalhes = []
    for marcacao in marcacoes.order_by('-data_criacao')[:50]:  # Limita a 50 registros
        marcacoes_detalhes.append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'cliente': marcacao.cliente.nome,
            'data': marcacao.data_marcacao.strftime('%d/%m/%Y'),
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'valor': float(marcacao.valor),
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
            'origem': marcacao.origem,
            'destino': marcacao.destino,
        })
    
    return JsonResponse({
        'titulo': titulo,
        'periodo': periodo,
        'data_inicio': data_inicio.strftime('%d/%m/%Y'),
        'data_fim': data_fim.strftime('%d/%m/%Y'),
        'total_marcacoes': total_marcacoes,
        'faturamento_total': float(faturamento_total),
        'marcacoes_por_status': marcacoes_por_status,
        'marcacoes_por_servico': marcacoes_por_servico,
        'marcacoes_detalhes': marcacoes_detalhes,
    })

# ========== API PARA MODAIS ==========
@login_required
def api_clientes_search(request):
    """API para busca rápida de clientes"""
    query = request.GET.get('q', '')
    
    if query:
        clientes = Cliente.objects.filter(
            Q(nome__icontains=query) |
            Q(telefone__icontains=query)
        )[:10]
        
        results = []
        for cliente in clientes:
            results.append({
                'id': cliente.id,
                'nome': cliente.nome,
                'telefone': cliente.telefone,
                'email': cliente.email,
                'tipo': cliente.get_tipo_display(),
                'tipo_raw': cliente.tipo,
            })
    else:
        results = []
    
    return JsonResponse({'results': results})

@login_required
def api_marcacoes_hoje(request):
    """API para marcações de hoje"""
    hoje = timezone.now().date()
    
    marcacoes = Marcacao.objects.filter(data_marcacao=hoje).select_related('cliente', 'tipo_servico').order_by('hora_marcacao')
    
    results = []
    for marcacao in marcacoes:
        results.append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'cliente': marcacao.cliente.nome,
            'cliente_telefone': marcacao.cliente.telefone,
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'servico_id': marcacao.tipo_servico.id if marcacao.tipo_servico else None,
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
            'valor': float(marcacao.valor),
            'origem': marcacao.origem,
            'destino': marcacao.destino,
            'badge_class': f'badge-{marcacao.status}',
        })
    
    return JsonResponse({'marcacoes': results, 'total': len(results)})

# ========== CALENDÁRIO ==========
@login_required
def calendario(request):
    """API para dados do calendário"""
    ano = request.GET.get('ano', timezone.now().year)
    mes = request.GET.get('mes', timezone.now().month)
    
    try:
        ano = int(ano)
        mes = int(mes)
    except:
        ano = timezone.now().year
        mes = timezone.now().month
    
    # Primeiro dia do mês
    data_inicio = timezone.datetime(ano, mes, 1).date()
    
    # Último dia do mês
    if mes == 12:
        data_fim = timezone.datetime(ano + 1, 1, 1).date() - timedelta(days=1)
    else:
        data_fim = timezone.datetime(ano, mes + 1, 1).date() - timedelta(days=1)
    
    # Marcações do mês
    marcacoes = Marcacao.objects.filter(
        data_marcacao__range=[data_inicio, data_fim]
    ).select_related('cliente', 'tipo_servico')
    
    # Agrupar por dia
    marcacoes_por_dia = {}
    for marcacao in marcacoes:
        dia = marcacao.data_marcacao.day
        if dia not in marcacoes_por_dia:
            marcacoes_por_dia[dia] = []
        marcacoes_por_dia[dia].append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'cliente': marcacao.cliente.nome,
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
        })
    
    # Dias do mês
    calendario_mes = monthcalendar(ano, mes)
    
    # Mês anterior e próximo
    if mes == 1:
        mes_anterior = 12
        ano_anterior = ano - 1
    else:
        mes_anterior = mes - 1
        ano_anterior = ano
    
    if mes == 12:
        mes_proximo = 1
        ano_proximo = ano + 1
    else:
        mes_proximo = mes + 1
        ano_proximo = ano
    
    month_names = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 
                   'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
    
    return JsonResponse({
        'ano': ano,
        'mes': mes,
        'mes_nome': month_names[mes - 1],
        'calendario_mes': calendario_mes,
        'marcacoes_por_dia': marcacoes_por_dia,
        'mes_anterior': mes_anterior,
        'ano_anterior': ano_anterior,
        'mes_proximo': mes_proximo,
        'ano_proximo': ano_proximo,
        'hoje': timezone.now().date().strftime('%Y-%m-%d'),
        'dia_hoje': timezone.now().date().day,
    })

# ========== PAGAMENTOS ==========
@login_required
@require_POST
def pagamento_create(request, marcacao_id):
    """Cria novo pagamento via AJAX"""
    marcacao = get_object_or_404(Marcacao, pk=marcacao_id)
    
    valor = request.POST.get('valor')
    forma_pagamento = request.POST.get('forma_pagamento')
    observacoes = request.POST.get('observacoes', '')
    
    try:
        valor = float(valor)
    except:
        valor = 0
    
    if valor <= 0:
        return JsonResponse({
            'success': False,
            'message': 'Valor do pagamento deve ser maior que zero!'
        }, status=400)
    
    pagamento = Pagamento.objects.create(
        marcacao=marcacao,
        valor=valor,
        forma_pagamento=forma_pagamento,
        observacoes=observacoes,
        status='pago' if valor >= marcacao.valor else 'parcial'
    )
    
    # Se o pagamento completar o valor, atualiza status da marcação
    total_pago = marcacao.pagamentos.filter(status='pago').aggregate(Sum('valor'))['valor__sum'] or 0
    
    if total_pago >= marcacao.valor and marcacao.status == 'confirmado':
        marcacao.status = 'em_andamento'
        marcacao.save()
    
    return JsonResponse({
        'success': True,
        'message': 'Pagamento registrado com sucesso!',
        'pagamento': {
            'id': pagamento.id,
            'valor': float(pagamento.valor),
            'forma_pagamento': pagamento.forma_pagamento,
            'status': pagamento.status,
            'status_display': pagamento.get_status_display(),
            'observacoes': pagamento.observacoes,
            'data_criacao': pagamento.data_criacao.strftime('%d/%m/%Y %H:%M'),
        },
        'marcacao_status': marcacao.status,
        'marcacao_status_display': marcacao.get_status_display(),
    })



@login_required
def api_estatisticas_graficos(request):
    """API para dados dos gráficos"""
    hoje = timezone.now().date()
    
    # 1. Distribuição de status
    status_distribution = Marcacao.objects.values('status').annotate(
        total=Count('id')
    )
    
    # 2. Faturamento dos últimos 6 meses
    meses = []
    faturamento_mensal = []
    
    for i in range(5, -1, -1):  # Últimos 6 meses
        mes_data = timezone.now() - timedelta(days=30 * i)
        mes = mes_data.strftime('%b')
        ano_mes = mes_data.strftime('%Y-%m')
        
        faturamento = Marcacao.objects.filter(
            data_criacao__year=mes_data.year,
            data_criacao__month=mes_data.month,
            status='concluido'
        ).aggregate(Sum('valor'))['valor__sum'] or 0
        
        meses.append(mes)
        faturamento_mensal.append(float(faturamento))
    
    # 3. Novos clientes nos últimos 6 meses
    novos_clientes = []
    
    for i in range(5, -1, -1):
        mes_data = timezone.now() - timedelta(days=30 * i)
        
        novos = Cliente.objects.filter(
            data_cadastro__year=mes_data.year,
            data_cadastro__month=mes_data.month
        ).count()
        
        novos_clientes.append(novos)
    
    # 4. Tipos de cliente
    tipos_cliente = Cliente.objects.values('tipo').annotate(
        total=Count('id')
    )
    
    # 5. Top serviços mais solicitados
    top_servicos = Marcacao.objects.values(
        'tipo_servico__nome'
    ).annotate(
        total=Count('id'),
        valor_total=Sum('valor')
    ).order_by('-total')[:5]
    
    return JsonResponse({
        'status_distribution': list(status_distribution),
        'faturamento_mensal': {
            'meses': meses,
            'valores': faturamento_mensal
        },
        'novos_clientes': {
            'meses': meses,
            'valores': novos_clientes
        },
        'tipos_cliente': list(tipos_cliente),
        'top_servicos': list(top_servicos)
    })



# ========== FUNCIONÁRIOS ==========
@login_required
def funcionarios_list(request):
    """Retorna lista de funcionários em JSON"""
    funcionarios = Funcionario.objects.all().select_related('user')
    
    funcionarios_data = []
    for funcionario in funcionarios:
        funcionarios_data.append({
            'id': funcionario.id,
            'codigo': funcionario.codigo,
            'nome': funcionario.nome,
            'telefone': funcionario.telefone,
            'email': funcionario.email,
            'especialidade': funcionario.especialidade,
            'disponivel': funcionario.disponivel,
            'status': funcionario.status,
            'status_display': funcionario.get_status_display(),
            'cor_agenda': funcionario.cor_agenda,
            'horario_inicio': funcionario.horario_trabalho_inicio.strftime('%H:%M'),
            'horario_fim': funcionario.horario_trabalho_fim.strftime('%H:%M'),
            'marcacoes_hoje': funcionario.marcacoes.filter(
                data_marcacao=timezone.now().date(),
                status__in=['pendente', 'confirmado', 'em_andamento']
            ).count(),
        })
    
    return JsonResponse({'funcionarios': funcionarios_data})

@login_required
@require_POST
def funcionario_create(request):
    """Cria novo funcionário via AJAX"""
    form = FuncionarioForm(request.POST)
    if form.is_valid():
        funcionario = form.save(commit=False)
        
        # Se foi selecionado um usuário, vincula
        usuario = form.cleaned_data.get('usuario')
        if usuario:
            funcionario.user = usuario
        
        funcionario.save()
        
        # Cria notificação
        notificacao = NotificacaoSistema.objects.create(
            usuario=request.user,
            tipo='success',
            titulo='Novo funcionário cadastrado',
            mensagem=f'Funcionário {funcionario.nome} foi cadastrado com sucesso.',
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Funcionário cadastrado com sucesso!',
            'funcionario': {
                'id': funcionario.id,
                'nome': funcionario.nome,
                'codigo': funcionario.codigo,
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'errors': form.errors
        }, status=400)

@login_required
def funcionario_detail(request, pk):
    """Retorna detalhes do funcionário em JSON"""
    funcionario = get_object_or_404(Funcionario, pk=pk)
    
    # Marcações do funcionário para hoje
    hoje = timezone.now().date()
    marcacoes_hoje = funcionario.marcacoes.filter(
        data_marcacao=hoje
    ).select_related('cliente', 'tipo_servico').order_by('hora_marcacao')
    
    marcacoes_data = []
    for marcacao in marcacoes_hoje:
        marcacoes_data.append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'cliente': marcacao.cliente.nome,
            'cliente_telefone': marcacao.cliente.telefone,
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'hora_fim': marcacao.hora_fim_estimada.strftime('%H:%M') if marcacao.hora_fim_estimada else '',
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
            'prioridade': marcacao.prioridade,
            'origem': marcacao.origem,
            'destino': marcacao.destino,
            'observacoes_importantes': marcacao.observacoes_importantes,
        })
    
    # Estatísticas do funcionário
    estatisticas = {
        'total_marcacoes': funcionario.marcacoes.count(),
        'marcacoes_mes': funcionario.marcacoes.filter(
            data_criacao__month=timezone.now().month,
            data_criacao__year=timezone.now().year
        ).count(),
        'marcacoes_concluidas': funcionario.marcacoes.filter(status='concluido').count(),
        'taxa_conclusao': 0,
    }
    
    if funcionario.marcacoes.count() > 0:
        estatisticas['taxa_conclusao'] = round(
            (funcionario.marcacoes.filter(status='concluido').count() / funcionario.marcacoes.count()) * 100, 1
        )
    
    return JsonResponse({
        'funcionario': {
            'id': funcionario.id,
            'codigo': funcionario.codigo,
            'nome': funcionario.nome,
            'telefone': funcionario.telefone,
            'email': funcionario.email,
            'especialidade': funcionario.especialidade,
            'cor_agenda': funcionario.cor_agenda,
            'disponivel': funcionario.disponivel,
            'status': funcionario.status,
            'status_display': funcionario.get_status_display(),
            'horario_inicio': funcionario.horario_trabalho_inicio.strftime('%H:%M'),
            'horario_fim': funcionario.horario_trabalho_fim.strftime('%H:%M'),
            'data_admissao': funcionario.data_admissao.strftime('%d/%m/%Y'),
            'observacoes': funcionario.observacoes,
        },
        'marcacoes_hoje': marcacoes_data,
        'estatisticas': estatisticas,
    })

# ========== PAINEL DIÁRIO E SEMANAL ==========
@login_required
def painel_diario(request):
    """Painel diário com todas as marcações do dia"""
    data = request.GET.get('data', timezone.now().date().strftime('%Y-%m-%d'))
    
    try:
        data_obj = datetime.strptime(data, '%Y-%m-%d').date()
    except:
        data_obj = timezone.now().date()
    
    # Marcações do dia agrupadas por funcionário
    funcionarios = Funcionario.objects.filter(disponivel=True)
    
    painel_data = []
    for funcionario in funcionarios:
        marcacoes = funcionario.marcacoes.filter(
            data_marcacao=data_obj
        ).select_related('cliente', 'tipo_servico').order_by('hora_marcacao')
        
        marcacoes_data = []
        for marcacao in marcacoes:
            marcacoes_data.append({
                'id': marcacao.id,
                'codigo': marcacao.codigo,
                'cliente': marcacao.cliente.nome,
                'cliente_telefone': marcacao.cliente.telefone,
                'hora_inicio': marcacao.hora_marcacao.strftime('%H:%M'),
                'hora_fim': marcacao.hora_fim_estimada.strftime('%H:%M') if marcacao.hora_fim_estimada else '',
                'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
                'status': marcacao.status,
                'status_display': marcacao.get_status_display(),
                'prioridade': marcacao.prioridade,
                'prioridade_display': marcacao.get_prioridade_display(),
                'origem': marcacao.origem,
                'destino': marcacao.destino,
                'observacoes_importantes': marcacao.observacoes_importantes,
                'observacoes': marcacao.observacoes,
                'badge_class': f'badge-{marcacao.status}',
                'prioridade_class': f'prioridade-{marcacao.prioridade}',
            })
        
        painel_data.append({
            'funcionario': {
                'id': funcionario.id,
                'nome': funcionario.nome,
                'codigo': funcionario.codigo,
                'cor': funcionario.cor_agenda,
            },
            'marcacoes': marcacoes_data,
            'total': len(marcacoes_data),
        })
    
    return JsonResponse({
        'data': data_obj.strftime('%d/%m/%Y'),
        'data_iso': data_obj.strftime('%Y-%m-%d'),
        'dia_semana': data_obj.strftime('%A'),
        'painel': painel_data,
    })

@login_required
def painel_semanal(request):
    """Painel semanal com marcações da semana"""
    data_inicio_str = request.GET.get('data_inicio', '')
    
    if data_inicio_str:
        try:
            data_inicio = datetime.strptime(data_inicio_str, '%Y-%m-%d').date()
        except:
            data_inicio = timezone.now().date() - timedelta(days=timezone.now().weekday())
    else:
        data_inicio = timezone.now().date() - timedelta(days=timezone.now().weekday())
    
    data_fim = data_inicio + timedelta(days=6)
    
    # Marcações da semana
    marcacoes = Marcacao.objects.filter(
        data_marcacao__range=[data_inicio, data_fim],
        status__in=['pendente', 'confirmado', 'em_andamento']
    ).select_related('cliente', 'tipo_servico', 'funcionario').order_by('data_marcacao', 'hora_marcacao')
    
    # Agrupar por dia
    dias_semana = []
    for i in range(7):
        dia_data = data_inicio + timedelta(days=i)
        
        marcacoes_dia = marcacoes.filter(data_marcacao=dia_data)
        
        dias_semana.append({
            'data': dia_data.strftime('%d/%m/%Y'),
            'data_iso': dia_data.strftime('%Y-%m-%d'),
            'dia_semana': dia_data.strftime('%A'),
            'marcacoes': [
                {
                    'id': m.id,
                    'codigo': m.codigo,
                    'cliente': m.cliente.nome,
                    'funcionario': m.funcionario.nome if m.funcionario else 'Não atribuído',
                    'funcionario_cor': m.funcionario.cor_agenda if m.funcionario else '#6c757d',
                    'hora': m.hora_marcacao.strftime('%H:%M'),
                    'servico': m.tipo_servico.nome if m.tipo_servico else '',
                    'status': m.status,
                    'prioridade': m.prioridade,
                    'origem': m.origem,
                    'destino': m.destino,
                }
                for m in marcacoes_dia
            ],
            'total': marcacoes_dia.count(),
        })
    
    return JsonResponse({
        'semana_inicio': data_inicio.strftime('%d/%m/%Y'),
        'semana_fim': data_fim.strftime('%d/%m/%Y'),
        'dias': dias_semana,
        'total_semana': marcacoes.count(),
    })

# ========== HISTÓRICO DE CLIENTE ==========
@login_required
def historico_cliente(request, cliente_id):
    """Retorna histórico completo do cliente"""
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    
    # Histórico de marcações
    marcacoes = cliente.marcacoes.all().select_related('tipo_servico', 'funcionario').order_by('-data_marcacao')
    
    # Histórico registrado manualmente
    historico_manual = HistoricoCliente.objects.filter(cliente=cliente).order_by('-data_criacao')
    
    # Estatísticas do cliente
    total_marcacoes = marcacoes.count()
    marcacoes_concluidas = marcacoes.filter(status='concluido').count()
    valor_total = marcacoes.filter(status='concluido').aggregate(Sum('valor'))['valor__sum'] or 0
    
    # Serviços mais frequentes
    servicos_frequentes = marcacoes.values('tipo_servico__nome').annotate(
        total=Count('id'),
        valor_total=Sum('valor')
    ).order_by('-total')[:5]
    
    marcacoes_data = []
    for marcacao in marcacoes[:20]:  # Limita a 20 registros
        marcacoes_data.append({
            'id': marcacao.id,
            'codigo': marcacao.codigo,
            'data': marcacao.data_marcacao.strftime('%d/%m/%Y'),
            'hora': marcacao.hora_marcacao.strftime('%H:%M'),
            'servico': marcacao.tipo_servico.nome if marcacao.tipo_servico else '',
            'funcionario': marcacao.funcionario.nome if marcacao.funcionario else '',
            'status': marcacao.status,
            'status_display': marcacao.get_status_display(),
            'valor': float(marcacao.valor),
            'origem': marcacao.origem,
            'destino': marcacao.destino,
            'observacoes_importantes': marcacao.observacoes_importantes,
            'observacoes': marcacao.observacoes,
        })
    
    historico_data = []
    for hist in historico_manual:
        historico_data.append({
            'tipo': hist.tipo,
            'tipo_display': hist.get_tipo_display(),
            'titulo': hist.titulo,
            'descricao': hist.descricao,
            'importante': hist.importante,
            'data': hist.data_criacao.strftime('%d/%m/%Y %H:%M'),
            'usuario': hist.usuario.username if hist.usuario else 'Sistema',
        })
    
    return JsonResponse({
        'cliente': {
            'id': cliente.id,
            'nome': cliente.nome,
            'telefone': cliente.telefone,
            'email': cliente.email,
            'tipo': cliente.get_tipo_display(),
            'codigo': cliente.codigo,
        },
        'estatisticas': {
            'total_marcacoes': total_marcacoes,
            'marcacoes_concluidas': marcacoes_concluidas,
            'taxa_conclusao': round((marcacoes_concluidas / total_marcacoes * 100), 1) if total_marcacoes > 0 else 0,
            'valor_total': float(valor_total),
            'valor_medio': float(valor_total / marcacoes_concluidas) if marcacoes_concluidas > 0 else 0,
        },
        'servicos_frequentes': list(servicos_frequentes),
        'marcacoes': marcacoes_data,
        'historico': historico_data,
    })

@login_required
@require_POST
def historico_cliente_add(request, cliente_id):
    """Adiciona registro ao histórico do cliente"""
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    
    tipo = request.POST.get('tipo')
    titulo = request.POST.get('titulo')
    descricao = request.POST.get('descricao')
    importante = request.POST.get('importante') == 'true'
    
    if not titulo or not descricao:
        return JsonResponse({
            'success': False,
            'message': 'Título e descrição são obrigatórios!'
        }, status=400)
    
    historico = HistoricoCliente.objects.create(
        cliente=cliente,
        tipo=tipo,
        titulo=titulo,
        descricao=descricao,
        importante=importante,
        usuario=request.user,
    )
    
    return JsonResponse({
        'success': True,
        'message': 'Registro adicionado ao histórico!',
        'registro': {
            'id': historico.id,
            'tipo': historico.tipo,
            'tipo_display': historico.get_tipo_display(),
            'titulo': historico.titulo,
            'descricao': historico.descricao,
            'importante': historico.importante,
            'data': historico.data_criacao.strftime('%d/%m/%Y %H:%M'),
        }
    })

# ========== RELATÓRIOS AVANÇADOS ==========
@login_required
def relatorios_avancados(request):
    """Relatórios avançados com filtros"""
    form = FiltroRelatorioForm(request.GET)
    
    if form.is_valid():
        data_inicio = form.cleaned_data.get('data_inicio')
        data_fim = form.cleaned_data.get('data_fim')
        funcionario_id = form.cleaned_data.get('funcionario')
        tipo_servico_id = form.cleaned_data.get('tipo_servico')
        status = form.cleaned_data.get('status')
        agrupar_por = form.cleaned_data.get('agrupar_por', 'dia')
        
        # Filtro base
        marcacoes = Marcacao.objects.all().select_related(
            'cliente', 'tipo_servico', 'funcionario'
        )
        
        if data_inicio:
            marcacoes = marcacoes.filter(data_marcacao__gte=data_inicio)
        if data_fim:
            marcacoes = marcacoes.filter(data_marcacao__lte=data_fim)
        if funcionario_id:
            marcacoes = marcacoes.filter(funcionario_id=funcionario_id)
        if tipo_servico_id:
            marcacoes = marcacoes.filter(tipo_servico_id=tipo_servico_id)
        if status:
            marcacoes = marcacoes.filter(status=status)
        
        # Dados para relatórios
        dados = {}
        
        if agrupar_por == 'dia':
            dados = marcacoes.values('data_marcacao').annotate(
                total=Count('id'),
                valor_total=Sum('valor'),
                concluidas=Count('id', filter=models.Q(status='concluido'))
            ).order_by('data_marcacao')
            
        elif agrupar_por == 'funcionario':
            dados = marcacoes.values('funcionario__nome').annotate(
                total=Count('id'),
                valor_total=Sum('valor'),
                concluidas=Count('id', filter=models.Q(status='concluido'))
            ).order_by('-total')
            
        elif agrupar_por == 'servico':
            dados = marcacoes.values('tipo_servico__nome').annotate(
                total=Count('id'),
                valor_total=Sum('valor'),
                concluidas=Count('id', filter=models.Q(status='concluido'))
            ).order_by('-total')
            
        elif agrupar_por == 'cliente':
            dados = marcacoes.values('cliente__nome').annotate(
                total=Count('id'),
                valor_total=Sum('valor'),
                concluidas=Count('id', filter=models.Q(status='concluido'))
            ).order_by('-total').filter(total__gt=1)  # Só clientes com mais de 1 marcação
            
        elif agrupar_por == 'semana':
            # Agrupa por semana
            from django.db.models.functions import TruncWeek
            dados = marcacoes.annotate(
                semana=TruncWeek('data_marcacao')
            ).values('semana').annotate(
                total=Count('id'),
                valor_total=Sum('valor'),
                concluidas=Count('id', filter=models.Q(status='concluido'))
            ).order_by('semana')
        
        # Estatísticas gerais
        estatisticas = {
            'total_marcacoes': marcacoes.count(),
            'marcacoes_concluidas': marcacoes.filter(status='concluido').count(),
            'faturamento_total': marcacoes.filter(status='concluido').aggregate(Sum('valor'))['valor__sum'] or 0,
            'taxa_conclusao': 0,
            'valor_medio': 0,
        }
        
        if marcacoes.count() > 0:
            estatisticas['taxa_conclusao'] = round(
                (marcacoes.filter(status='concluido').count() / marcacoes.count()) * 100, 1
            )
        
        concluidas = marcacoes.filter(status='concluido')
        if concluidas.count() > 0:
            estatisticas['valor_medio'] = round(
                concluidas.aggregate(Sum('valor'))['valor__sum'] / concluidas.count(), 2
            )
        
        # Top 5 funcionários mais ativos
        top_funcionarios = marcacoes.values('funcionario__nome').annotate(
            total=Count('id'),
            concluidas=Count('id', filter=models.Q(status='concluido'))
        ).order_by('-total')[:5]
        
        # Top 5 serviços mais solicitados
        top_servicos = marcacoes.values('tipo_servico__nome').annotate(
            total=Count('id'),
            valor_total=Sum('valor')
        ).order_by('-total')[:5]
        
        # Top 5 clientes mais frequentes
        top_clientes = marcacoes.values('cliente__nome', 'cliente__telefone').annotate(
            total=Count('id'),
            ultima_marcacao=Max('data_marcacao')
        ).order_by('-total')[:5]
        
        return JsonResponse({
            'success': True,
            'filtros': {
                'data_inicio': data_inicio.strftime('%d/%m/%Y') if data_inicio else '',
                'data_fim': data_fim.strftime('%d/%m/%Y') if data_fim else '',
                'agrupar_por': agrupar_por,
            },
            'dados': list(dados),
            'estatisticas': estatisticas,
            'top_funcionarios': list(top_funcionarios),
            'top_servicos': list(top_servicos),
            'top_clientes': list(top_clientes),
        })
    
    return JsonResponse({
        'success': False,
        'errors': form.errors
    }, status=400)

# ========== CONFIGURAÇÕES DE NOTIFICAÇÃO ==========
@login_required
def configurar_notificacoes(request):
    """API para configurar notificações"""
    if request.method == 'POST':
        tipo = request.POST.get('tipo')
        ativo = request.POST.get('ativo') == 'true'
        enviar_email = request.POST.get('enviar_email') == 'true'
        enviar_sms = request.POST.get('enviar_sms') == 'true'
        horas_antecedencia = request.POST.get('horas_antecedencia', 24)
        
        try:
            horas_antecedencia = int(horas_antecedencia)
        except:
            horas_antecedencia = 24
        
        config, created = ConfiguracaoNotificacao.objects.get_or_create(tipo=tipo)
        config.ativo = ativo
        config.enviar_email = enviar_email
        config.enviar_sms = enviar_sms
        config.horas_antecedencia = horas_antecedencia
        config.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Configuração atualizada!',
            'config': {
                'tipo': config.tipo,
                'tipo_display': config.get_tipo_display(),
                'ativo': config.ativo,
                'enviar_email': config.enviar_email,
                'enviar_sms': config.enviar_sms,
                'horas_antecedencia': config.horas_antecedencia,
            }
        })
    
    # GET: Retorna todas as configurações
    configs = ConfiguracaoNotificacao.objects.all()
    configs_data = []
    
    for config in configs:
        configs_data.append({
            'tipo': config.tipo,
            'tipo_display': config.get_tipo_display(),
            'ativo': config.ativo,
            'enviar_email': config.enviar_email,
            'enviar_sms': config.enviar_sms,
            'horas_antecedencia': config.horas_antecedencia,
        })
    
    return JsonResponse({'configuracoes': configs_data})

# ========== VERIFICAR DISPONIBILIDADE ==========
@login_required
def verificar_disponibilidade(request):
    """Verifica disponibilidade de funcionário em um horário"""
    funcionario_id = request.GET.get('funcionario_id')
    data = request.GET.get('data')
    hora = request.GET.get('hora')
    duracao = request.GET.get('duracao', 1)
    
    try:
        funcionario = Funcionario.objects.get(id=funcionario_id)
        data_obj = datetime.strptime(data, '%Y-%m-%d').date()
        hora_obj = datetime.strptime(hora, '%H:%M').time()
        duracao = int(duracao)
    except:
        return JsonResponse({
            'success': False,
            'message': 'Dados inválidos!'
        }, status=400)
    
    # Verifica se funcionário está disponível
    if not funcionario.disponivel or funcionario.status != 'ativo':
        return JsonResponse({
            'disponivel': False,
            'motivo': f'Funcionário {funcionario.nome} não está disponível.'
        })
    
    # Verifica se está dentro do horário de trabalho
    hora_inicio_trabalho = datetime.combine(data_obj, funcionario.horario_trabalho_inicio)
    hora_fim_trabalho = datetime.combine(data_obj, funcionario.horario_trabalho_fim)
    hora_marcacao = datetime.combine(data_obj, hora_obj)
    hora_fim_marcacao = hora_marcacao + timedelta(hours=duracao)
    
    if hora_marcacao < hora_inicio_trabalho or hora_fim_marcacao > hora_fim_trabalho:
        return JsonResponse({
            'disponivel': False,
            'motivo': f'Horário fora do período de trabalho ({funcionario.horario_trabalho_inicio.strftime("%H:%M")} - {funcionario.horario_trabalho_fim.strftime("%H:%M")})'
        })
    
    # Verifica conflitos com outras marcações
    conflitos = Marcacao.objects.filter(
        funcionario=funcionario,
        data_marcacao=data_obj,
        status__in=['pendente', 'confirmado', 'em_andamento']
    )
    
    for marcacao in conflitos:
        hora_inicio_existente = datetime.combine(data_obj, marcacao.hora_marcacao)
        hora_fim_existente = datetime.combine(data_obj, marcacao.hora_fim_estimada) if marcacao.hora_fim_estimada else hora_inicio_existente + timedelta(hours=1)
        
        # Verifica se há sobreposição
        if (hora_marcacao < hora_fim_existente and hora_fim_marcacao > hora_inicio_existente):
            return JsonResponse({
                'disponivel': False,
                'motivo': f'Conflito com marcação {marcacao.codigo} ({marcacao.hora_marcacao.strftime("%H:%M")} - {hora_fim_existente.time().strftime("%H:%M")})'
            })
    
    return JsonResponse({
        'disponivel': True,
        'funcionario': funcionario.nome,
        'horario_trabalho': f'{funcionario.horario_trabalho_inicio.strftime("%H:%M")} - {funcionario.horario_trabalho_fim.strftime("%H:%M")}'
    })

# ========== ENVIAR LEMBRETE ==========
@login_required
@require_POST
def enviar_lembrete(request, marcacao_id):
    """Envia lembrete manualmente para uma marcação"""
    marcacao = get_object_or_404(Marcacao, pk=marcacao_id)
    tipo = request.POST.get('tipo', 'lembrete_24h')
    
    # Verifica se já existe lembrete recente
    existe = LembreteAgendado.objects.filter(
        marcacao=marcacao,
        tipo=tipo,
        enviado=False
    ).exists()
    
    if existe:
        return JsonResponse({
            'success': False,
            'message': 'Já existe um lembrete agendado para esta marcação!'
        })
    
    # Calcula quando enviar
    data_hora_marcacao = datetime.combine(marcacao.data_marcacao, marcacao.hora_marcacao)
    
    if tipo == 'lembrete_24h':
        data_hora_envio = data_hora_marcacao - timedelta(hours=24)
    elif tipo == 'lembrete_1h':
        data_hora_envio = data_hora_marcacao - timedelta(hours=1)
    else:
        data_hora_envio = timezone.now()
    
    # Cria lembrete
    lembrete = LembreteAgendado.objects.create(
        marcacao=marcacao,
        tipo=tipo,
        data_hora_envio=data_hora_envio,
    )
    
    # Tenta enviar imediatamente se for para agora
    if data_hora_envio <= timezone.now():
        try:
            enviar_notificacao_lembrete(lembrete)
            lembrete.enviado = True
            lembrete.data_envio = timezone.now()
            lembrete.save()
        except Exception as e:
            logger.error(f"Erro ao enviar lembrete: {e}")
    
    return JsonResponse({
        'success': True,
        'message': 'Lembrete agendado com sucesso!',
        'lembrete': {
            'id': lembrete.id,
            'tipo': lembrete.tipo,
            'data_hora_envio': lembrete.data_hora_envio.strftime('%d/%m/%Y %H:%M'),
            'enviado': lembrete.enviado,
        }
    })

def enviar_notificacao_lembrete(lembrete):
    """Envia notificação de lembrete"""
    marcacao = lembrete.marcacao
    
    if not marcacao.notificar_cliente:
        return
    
    # Configuração de notificação
    try:
        config = ConfiguracaoNotificacao.objects.get(tipo=lembrete.tipo)
        if not config.ativo or not config.enviar_email:
            return
    except ConfiguracaoNotificacao.DoesNotExist:
        return
    
    # Envia email para cliente
    if marcacao.cliente.email:
        if lembrete.tipo == 'lembrete_24h':
            subject = f'⏰ LEMBRETE: Sua marcação é amanhã às {marcacao.hora_marcacao.strftime("%H:%M")}'
            mensagem = f'''Olá {marcacao.cliente.nome},

Este é um lembrete da sua marcação agendada para AMANHÃ:

DETALHES:
• Código: {marcacao.codigo}
• Data: {marcacao.data_marcacao.strftime("%d/%m/%Y")}
• Hora: {marcacao.hora_marcacao.strftime("%H:%M")}
• Serviço: {marcacao.tipo_servico.nome if marcacao.tipo_servico else "Não especificado"}
• Origem: {marcacao.origem}
• Destino: {marcacao.destino}
• Funcionário responsável: {marcacao.funcionario.nome if marcacao.funcionario else "A definir"}

Por favor, confirme sua presença ou entre em contato se precisar remarcar.

Atenciosamente,
Equipe da Empresa'''
        else:  # lembrete_1h
            subject = f'⏰ LEMBRETE: Sua marcação é em 1 hora ({marcacao.hora_marcacao.strftime("%H:%M")})'
            mensagem = f'''Olá {marcacao.cliente.nome},

SUA MARCAÇÃO É EM 1 HORA!

DETALHES:
• Código: {marcacao.codigo}
• Hora: {marcacao.hora_marcacao.strftime("%H:%M")}
• Serviço: {marcacao.tipo_servico.nome if marcacao.tipo_servico else "Não especificado"}
• Origem: {marcacao.origem}
• Funcionário: {marcacao.funcionario.nome if marcacao.funcionario else "A definir"}

Por favor, esteja no local de origem com antecedência.

Atenciosamente,
Equipe da Empresa'''
        
        try:
            send_mail(
                subject=subject,
                message=mensagem,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[marcacao.cliente.email],
                fail_silently=True,
            )
            logger.info(f"Lembrete {lembrete.tipo} enviado para {marcacao.cliente.email}")
            lembrete.resultado = 'Email enviado com sucesso'
        except Exception as e:
            logger.error(f"Erro ao enviar lembrete por email: {e}")
            lembrete.resultado = f'Erro ao enviar email: {str(e)}'