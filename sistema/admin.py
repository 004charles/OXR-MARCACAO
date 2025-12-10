from django.contrib import admin

# sistema/admin.py
from django.contrib import admin
from .models import *

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'nome', 'telefone', 'email', 'tipo', 'data_cadastro']
    search_fields = ['nome', 'telefone', 'email', 'bi_passaporte']
    list_filter = ['tipo', 'data_cadastro']
    readonly_fields = ['codigo']

@admin.register(Marcacao)
class MarcacaoAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'cliente', 'data_marcacao', 'hora_marcacao', 
                   'origem', 'destino', 'valor', 'status']
    list_filter = ['status', 'data_marcacao', 'tipo_servico']
    search_fields = ['codigo', 'cliente__nome', 'origem', 'destino']
    readonly_fields = ['codigo', 'data_criacao', 'data_atualizacao']
    date_hierarchy = 'data_marcacao'

@admin.register(TipoServico)
class TipoServicoAdmin(admin.ModelAdmin):
    list_display = ['nome', 'preco_base', 'duracao_estimada', 'ativo']
    list_filter = ['ativo']

@admin.register(NotificacaoSistema)
class NotificacaoSistemaAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'tipo', 'titulo', 'lida', 'data_criacao']
    list_filter = ['tipo', 'lida', 'data_criacao']
    readonly_fields = ['data_criacao']

@admin.register(HistoricoMarcacao)
class HistoricoMarcacaoAdmin(admin.ModelAdmin):
    list_display = ['marcacao', 'acao', 'usuario', 'data_hora']
    readonly_fields = ['data_hora']
    date_hierarchy = 'data_hora'

@admin.register(Pagamento)
class PagamentoAdmin(admin.ModelAdmin):
    list_display = ['marcacao', 'valor', 'forma_pagamento', 'status', 'data_criacao']
    list_filter = ['status', 'data_criacao']
    readonly_fields = ['data_criacao']

@admin.register(ConfiguracaoSistema)
class ConfiguracaoSistemaAdmin(admin.ModelAdmin):
    list_display = ['chave', 'valor', 'descricao']
    search_fields = ['chave', 'descricao']


admin.site.register(Funcionario)