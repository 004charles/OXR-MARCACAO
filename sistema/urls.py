# sistema/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Autenticação
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard (página principal)
    path('', views.dashboard, name='dashboard'),
    
    # Clientes (APIs para o modal)
    path('api/clientes/', views.clientes_list, name='clientes_list'),
    path('api/clientes/novo/', views.cliente_create, name='cliente_create'),
    path('api/clientes/<int:pk>/editar/', views.cliente_edit, name='cliente_edit'),
    path('api/clientes/<int:pk>/', views.cliente_detail, name='cliente_detail'),
    
    # Marcações (APIs para o modal)
    path('api/marcacoes/', views.marcacoes_list, name='marcacoes_list'),
    path('api/marcacoes/novo/', views.marcacao_create, name='marcacao_create'),
    path('api/marcacoes/<int:pk>/editar/', views.marcacao_edit, name='marcacao_edit'),
    path('api/marcacoes/<int:pk>/', views.marcacao_detail, name='marcacao_detail'),
    path('api/marcacoes/<int:pk>/status/', views.marcacao_change_status, name='marcacao_change_status'),
    path('api/marcacoes/pendentes/', views.marcacoes_pendentes, name='marcacoes_pendentes'),
    
    # Tipos de Serviço (APIs para o modal)
    path('api/servicos/', views.tipos_servico_list, name='tipos_servico_list'),
    path('api/servicos/novo/', views.tipo_servico_create, name='tipo_servico_create'),
    path('api/servicos/json/', views.api_servicos_json, name='api_servicos_json'),
    
    # Notificações (APIs para o modal)
    path('api/notificacoes/', views.notificacoes_list, name='notificacoes_list'),
    path('api/notificacoes/<int:pk>/marcar-lida/', views.marcar_notificacao_lida, name='marcar_notificacao_lida'),
    path('api/notificacoes/contador/', views.notificacoes_count, name='notificacoes_count'),
    
    # Relatórios (APIs para o modal)
    path('api/relatorios/', views.relatorios, name='relatorios'),
    
    # Calendário (API para o modal)
    path('api/calendario/', views.calendario, name='calendario'),
    
    # Pagamentos (API para o modal)
    path('api/marcacoes/<int:marcacao_id>/pagamento/', views.pagamento_create, name='pagamento_create'),
    
    # APIs rápidas
    path('api/clientes/search/', views.api_clientes_search, name='api_clientes_search'),
    path('api/marcacoes/hoje/', views.api_marcacoes_hoje, name='api_marcacoes_hoje'),

    # Novas URLs para as funcionalidades adicionadas
    path('api/funcionarios/', views.funcionarios_list, name='funcionarios_list'),
    path('api/funcionarios/novo/', views.funcionario_create, name='funcionario_create'),
    path('api/funcionarios/<int:pk>/', views.funcionario_detail, name='funcionario_detail'),
    path('api/painel/diario/', views.painel_diario, name='painel_diario'),
    path('api/painel/semanal/', views.painel_semanal, name='painel_semanal'),
    path('api/clientes/<int:cliente_id>/historico/', views.historico_cliente, name='historico_cliente'),
    path('api/clientes/<int:cliente_id>/historico/add/', views.historico_cliente_add, name='historico_cliente_add'),
    path('api/relatorios/avancados/', views.relatorios_avancados, name='relatorios_avancados'),
    path('api/configuracoes/notificacoes/', views.configurar_notificacoes, name='configurar_notificacoes'),
    path('api/disponibilidade/verificar/', views.verificar_disponibilidade, name='verificar_disponibilidade'),
    path('api/marcacoes/<int:marcacao_id>/enviar-lembrete/', views.enviar_lembrete, name='enviar_lembrete'),
]