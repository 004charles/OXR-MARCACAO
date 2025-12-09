from django.db import models
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class Cliente(models.Model):
    TIPO_CLIENTE = [
        ('regular', 'Regular'),
        ('vip', 'VIP'),
        ('empresa', 'Empresa'),
    ]
    
    codigo = models.CharField(max_length=20, unique=True, editable=False)
    nome = models.CharField(max_length=200)
    telefone = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    bi_passaporte = models.CharField(max_length=50, blank=True, null=True)
    endereco = models.TextField(blank=True, null=True)
    tipo = models.CharField(max_length=20, choices=TIPO_CLIENTE, default='regular')
    data_cadastro = models.DateTimeField(auto_now_add=True)
    observacoes = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['nome']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
    
    def save(self, *args, **kwargs):
        if not self.codigo:
            # Gera código automático: CLI-0001
            ultimo = Cliente.objects.order_by('id').last()
            if ultimo and ultimo.codigo:
                try:
                    ultimo_num = int(ultimo.codigo.split('-')[1])
                    self.codigo = f'CLI-{ultimo_num + 1:04d}'
                except:
                    self.codigo = f'CLI-0001'
            else:
                self.codigo = 'CLI-0001'
        
        # Verifica se é novo cliente para notificação
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new:
            logger.info(f"Novo cliente cadastrado: {self.nome} - ID: {self.id}")
            try:
                self.enviar_notificacao_novo_cliente()
                self.enviar_email_boas_vindas()
            except Exception as e:
                logger.error(f"Erro ao enviar notificações para cliente {self.nome}: {e}")
    
    def enviar_notificacao_novo_cliente(self):
        """Envia notificação por email sobre novo cliente para ADMIN"""
        if not hasattr(settings, 'ADMIN_EMAIL') or not settings.ADMIN_EMAIL:
            logger.warning("ADMIN_EMAIL não configurado no settings.py")
            return
            
        subject = f'🎉 NOVO CLIENTE CADASTRADO: {self.nome}'
        
        # Mensagem para o admin
        mensagem_admin = f'''======================================
NOVO CLIENTE CADASTRADO NO SISTEMA
======================================

INFORMAÇÕES DO CLIENTE:
Nome: {self.nome}
Telefone: {self.telefone}
Email: {self.email or "Não informado"}
BI/Passaporte: {self.bi_passaporte or "Não informado"}
Tipo: {self.get_tipo_display()}
Código: {self.codigo}
Data de cadastro: {self.data_cadastro.strftime("%d/%m/%Y %H:%M")}

ENDEREÇO:
{self.endereco or "Não informado"}

OBSERVAÇÕES:
{self.observacoes or "Nenhuma"}

======================================
Sistema de Gestão - {timezone.now().strftime("%d/%m/%Y %H:%M")}'''
        
        try:
            send_mail(
                subject=subject,
                message=mensagem_admin,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.ADMIN_EMAIL],
                fail_silently=True,  # Mude para False para ver erros
            )
            logger.info(f"Email de notificação enviado para admin sobre cliente {self.nome}")
        except Exception as e:
            logger.error(f"Erro ao enviar email para admin: {e}")
    
    def enviar_email_boas_vindas(self):
        """Envia email de boas-vindas para o cliente"""
        if not self.email:
            logger.info(f"Cliente {self.nome} não tem email cadastrado. Pulando email de boas-vindas.")
            return
        
        subject = f'🎉 Bem-vindo à nossa empresa, {self.nome}!'
        
        mensagem_cliente = f'''Olá {self.nome},

Seja muito bem-vindo(a) à nossa empresa!

Seu cadastro foi realizado com sucesso:

SEUS DADOS:
• Código do cliente: {self.codigo}
• Nome: {self.nome}
• Telefone: {self.telefone}
• Email: {self.email}
• Tipo: {self.get_tipo_display()}
• Data do cadastro: {self.data_cadastro.strftime("%d/%m/%Y")}

ESTAMOS À SUA DISPOSIÇÃO!
Use seu código de cliente ({self.codigo}) para fazer marcações em nosso sistema.

Agradecemos a sua confiança em nossos serviços!

Atenciosamente,
Equipe da Empresa
📞 {getattr(settings, 'DEFAULT_FROM_EMAIL', 'Contato')}'''
        
        try:
            send_mail(
                subject=subject,
                message=mensagem_cliente,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.email],
                fail_silently=True,
            )
            logger.info(f"Email de boas-vindas enviado para {self.email}")
        except Exception as e:
            logger.error(f"Erro ao enviar email de boas-vindas para {self.email}: {e}")
    
    def __str__(self):
        return f'{self.nome} ({self.telefone})'


class TipoServico(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True, null=True)
    preco_base = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    duracao_estimada = models.IntegerField(help_text="Duração em horas", default=1)
    ativo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Tipo de Serviço'
        verbose_name_plural = 'Tipos de Serviço'
    
    def __str__(self):
        return self.nome


class Marcacao(models.Model):
    STATUS_CHOICES = [
        ('pendente', '🟡 Pendente'),
        ('confirmado', '🟢 Confirmado'),
        ('em_andamento', '🔵 Em Andamento'),
        ('concluido', '✅ Concluído'),
        ('cancelado', '🔴 Cancelado'),
    ]
    
    codigo = models.CharField(max_length=20, unique=True, editable=False)
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='marcacoes')
    tipo_servico = models.ForeignKey(TipoServico, on_delete=models.SET_NULL, null=True, blank=True)
    data_marcacao = models.DateField()
    hora_marcacao = models.TimeField()
    origem = models.CharField(max_length=200)
    destino = models.CharField(max_length=200)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    observacoes = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendente')
    criado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='marcacoes_criadas')
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_atualizacao = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['data_marcacao', 'hora_marcacao']
        verbose_name = 'Marcação'
        verbose_name_plural = 'Marcações'
    
    def save(self, *args, **kwargs):
        # Gera código automático
        if not self.codigo:
            prefix = 'MAR'
            ano = timezone.now().strftime('%y')
            
            try:
                ultima = Marcacao.objects.filter(codigo__startswith=f'{prefix}{ano}').order_by('codigo').last()
                if ultima and ultima.codigo:
                    try:
                        ultimo_num = int(ultima.codigo.split('-')[1])
                        self.codigo = f'{prefix}{ano}-{ultimo_num + 1:04d}'
                    except:
                        self.codigo = f'{prefix}{ano}-0001'
                else:
                    self.codigo = f'{prefix}{ano}-0001'
            except:
                self.codigo = f'{prefix}{ano}-0001'
        
        # Verifica mudança de status
        old_status = None
        if self.pk:
            try:
                old = Marcacao.objects.get(pk=self.pk)
                old_status = old.status
            except Marcacao.DoesNotExist:
                old_status = None
        
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Se for nova marcação
        if is_new:
            logger.info(f"Nova marcação criada: {self.codigo} para {self.cliente.nome}")
            try:
                self.enviar_notificacao_nova_marcacao()
            except Exception as e:
                logger.error(f"Erro ao enviar notificação de nova marcação: {e}")
        
        # Notifica mudança de status
        if old_status and old_status != self.status:
            logger.info(f"Status da marcação {self.codigo} alterado: {old_status} -> {self.status}")
            try:
                self.enviar_notificacao_status(old_status)
            except Exception as e:
                logger.error(f"Erro ao enviar notificação de mudança de status: {e}")
    
    def enviar_notificacao_nova_marcacao(self):
        """Envia notificação sobre NOVA marcação criada"""
        # Notifica admin
        if hasattr(settings, 'ADMIN_EMAIL') and settings.ADMIN_EMAIL:
            subject = f'📅 NOVA MARCAÇÃO CRIADA: {self.codigo}'
            
            mensagem_admin = f'''======================================
NOVA MARCAÇÃO CRIADA NO SISTEMA
======================================

DETALHES DA MARCAÇÃO:
Código: {self.codigo}
Cliente: {self.cliente.nome}
Telefone: {self.cliente.telefone}
Email: {self.cliente.email or "Não informado"}

SERVIÇO:
Tipo: {self.tipo_servico.nome if self.tipo_servico else "Não especificado"}
Data: {self.data_marcacao.strftime("%d/%m/%Y")}
Hora: {self.hora_marcacao.strftime("%H:%M")}
Origem: {self.origem}
Destino: {self.destino}
Valor: kz {self.valor}
Status: {self.get_status_display()}

OBSERVAÇÕES:
{self.observacoes or "Nenhuma"}

Criado por: {self.criado_por.username if self.criado_por else "Sistema"}
Data/hora: {self.data_criacao.strftime("%d/%m/%Y %H:%M")}

======================================
Sistema de Gestão - {timezone.now().strftime("%d/%m/%Y %H:%M")}'''
            
            try:
                send_mail(
                    subject=subject,
                    message=mensagem_admin,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[settings.ADMIN_EMAIL],
                    fail_silently=True,
                )
                logger.info(f"Notificação de nova marcação enviada para admin: {self.codigo}")
            except Exception as e:
                logger.error(f"Erro ao enviar notificação de nova marcação para admin: {e}")
        
        # Notifica cliente
        if self.cliente.email:
            subject_cliente = f'📅 SUA MARCAÇÃO FOI CRIADA: {self.codigo}'
            
            mensagem_cliente = f'''Olá {self.cliente.nome},

Sua marcação foi criada com sucesso!

DETALHES DA SUA MARCAÇÃO:
• Código: {self.codigo}
• Tipo de serviço: {self.tipo_servico.nome if self.tipo_servico else "Não especificado"}
• Data: {self.data_marcacao.strftime("%d/%m/%Y")}
• Hora: {self.hora_marcacao.strftime("%H:%M")}
• Origem: {self.origem}
• Destino: {self.destino}
• Valor: kz {self.valor}
• Status atual: {self.get_status_display()}

OBSERVAÇÕES:
{self.observacoes or "Nenhuma observação adicional"}

Aguarde a confirmação da sua marcação.
Você receberá atualizações por email.

Atenciosamente,
Equipe da Empresa
📞 {getattr(settings, 'DEFAULT_FROM_EMAIL', 'Contato')}'''
            
            try:
                send_mail(
                    subject=subject_cliente,
                    message=mensagem_cliente,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[self.cliente.email],
                    fail_silently=True,
                )
                logger.info(f"Notificação de nova marcação enviada para cliente: {self.cliente.email}")
            except Exception as e:
                logger.error(f"Erro ao enviar notificação de nova marcação para cliente: {e}")
    
    def enviar_notificacao_status(self, status_anterior):
        """Envia notificação sobre mudança de status"""
        # Mapeamento de status para português
        status_traduzido = {
            'pendente': 'Pendente de confirmação',
            'confirmado': 'Confirmado',
            'em_andamento': 'Em andamento',
            'concluido': 'Concluído',
            'cancelado': 'Cancelado',
        }
        
        # Notifica admin
        if hasattr(settings, 'ADMIN_EMAIL') and settings.ADMIN_EMAIL:
            subject = f'📅 STATUS ALTERADO: {self.codigo}'
            
            mensagem_admin = f'''======================================
STATUS DE MARCAÇÃO ALTERADO
======================================

MARCAÇÃO:
Código: {self.codigo}
Cliente: {self.cliente.nome}
Telefone: {self.cliente.telefone}

ALTERAÇÃO DE STATUS:
Status anterior: {status_traduzido.get(status_anterior, status_anterior)}
Novo status: {status_traduzido.get(self.status, self.status)}

DETALHES:
Data: {self.data_marcacao.strftime("%d/%m/%Y")}
Hora: {self.hora_marcacao.strftime("%H:%M")}
Origem: {self.origem}
Destino: {self.destino}
Serviço: {self.tipo_servico.nome if self.tipo_servico else "Não especificado"}
Valor: kz {self.valor}

======================================
Sistema de Gestão - {timezone.now().strftime("%d/%m/%Y %H:%M")}'''
            
            try:
                send_mail(
                    subject=subject,
                    message=mensagem_admin,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[settings.ADMIN_EMAIL],
                    fail_silently=True,
                )
                logger.info(f"Notificação de mudança de status enviada para admin: {self.codigo}")
            except Exception as e:
                logger.error(f"Erro ao enviar notificação de mudança de status para admin: {e}")
        
        # Notifica cliente
        if self.cliente.email:
            # Mensagem personalizada baseada no novo status
            if self.status == 'confirmado':
                subject_cliente = f'✅ SUA MARCAÇÃO FOI CONFIRMADA: {self.codigo}'
                
                mensagem_cliente = f'''🎉 ÓTIMA NOTÍCIA, {self.cliente.nome}!

Sua marcação foi CONFIRMADA!

DETALHES CONFIRMADOS:
• Código: {self.codigo}
• Tipo de serviço: {self.tipo_servico.nome if self.tipo_servico else "Não especificado"}
• Data: {self.data_marcacao.strftime("%d/%m/%Y")}
• Hora: {self.hora_marcacao.strftime("%H:%M")}
• Origem: {self.origem}
• Destino: {self.destino}
• Valor: kz {self.valor}

Sua marcação está confirmada! Aguarde no local de origem na data e hora agendadas.

Atenciosamente,
Equipe da Empresa
📞 {getattr(settings, 'DEFAULT_FROM_EMAIL', 'Contato')}'''
                
            elif self.status == 'em_andamento':
                subject_cliente = f'🚗 SUA MARCAÇÃO ESTÁ EM ANDAMENTO: {self.codigo}'
                
                mensagem_cliente = f'''🚗 {self.cliente.nome}, SEU SERVIÇO ESTÁ A CAMINHO!

Sua marcação está EM ANDAMENTO!

DETALHES:
• Código: {self.codigo}
• Data: {self.data_marcacao.strftime("%d/%m/%Y")}
• Hora: {self.hora_marcacao.strftime("%H:%M")}
• Origem: {self.origem}
• Destino: {self.destino}

Aguarde no local de origem. Nossa equipe está a caminho!

Atenciosamente,
Equipe da Empresa
📞 {getattr(settings, 'DEFAULT_FROM_EMAIL', 'Contato')}'''
                
            elif self.status == 'concluido':
                subject_cliente = f'✅ SERVIÇO CONCLUÍDO: {self.codigo}'
                
                mensagem_cliente = f'''✅ {self.cliente.nome}, SEU SERVIÇO FOI CONCLUÍDO!

Sua marcação foi CONCLUÍDA com sucesso!

DETALHES DO SERVIÇO:
• Código: {self.codigo}
• Data: {self.data_marcacao.strftime("%d/%m/%Y")}
• Hora: {self.hora_marcacao.strftime("%H:%M")}
• Origem: {self.origem}
• Destino: {self.destino}
• Valor: kz {self.valor}

OBRIGADO POR ESCOLHER NOSSOS SERVIÇOS!

Esperamos tê-lo atendido bem. Até a próxima!

Atenciosamente,
Equipe da Empresa
📞 {getattr(settings, 'DEFAULT_FROM_EMAIL', 'Contato')}'''
                
            elif self.status == 'cancelado':
                subject_cliente = f'❌ MARCAÇÃO CANCELADA: {self.codigo}'
                
                mensagem_cliente = f'''❌ {self.cliente.nome}, INFORMAÇÃO IMPORTANTE!

Sua marcação foi CANCELADA.

DETALHES:
• Código: {self.codigo}
• Data: {self.data_marcacao.strftime("%d/%m/%Y")}
• Hora: {self.hora_marcacao.strftime("%H:%M")}
• Origem: {self.origem}
• Destino: {self.destino}

Motivo do cancelamento:
{self.observacoes or "Entre em contato conosco para mais informações."}

Sentimos muito por qualquer inconveniente.
Entre em contato para reagendar ou obter mais informações.

Atenciosamente,
Equipe da Empresa
📞 {getattr(settings, 'DEFAULT_FROM_EMAIL', 'Contato')}'''
                
            else:
                subject_cliente = f'📅 ATUALIZAÇÃO DA SUA MARCAÇÃO: {self.codigo}'
                
                mensagem_cliente = f'''Olá {self.cliente.nome},

Houve uma atualização no status da sua marcação.

DETALHES:
• Código: {self.codigo}
• Status anterior: {status_traduzido.get(status_anterior, status_anterior)}
• Novo status: {status_traduzido.get(self.status, self.status)}
• Data: {self.data_marcacao.strftime("%d/%m/%Y")}
• Hora: {self.hora_marcacao.strftime("%H:%M")}

Aguarde mais informações ou entre em contato conosco.

Atenciosamente,
Equipe da Empresa
📞 {getattr(settings, 'DEFAULT_FROM_EMAIL', 'Contato')}'''
            
            try:
                send_mail(
                    subject=subject_cliente,
                    message=mensagem_cliente,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[self.cliente.email],
                    fail_silently=True,
                )
                logger.info(f"Notificação de mudança de status enviada para cliente: {self.cliente.email}")
            except Exception as e:
                logger.error(f"Erro ao enviar notificação de mudança de status para cliente: {e}")
    
    def __str__(self):
        return f'{self.codigo} - {self.cliente.nome} - {self.data_marcacao}'


class NotificacaoSistema(models.Model):
    TIPO_CHOICES = [
        ('info', 'ℹ️ Informação'),
        ('success', '✅ Sucesso'),
        ('warning', '⚠️ Aviso'),
        ('danger', '🔴 Crítico'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notificacoes')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='info')
    titulo = models.CharField(max_length=200)
    mensagem = models.TextField()
    link = models.CharField(max_length=200, blank=True, null=True)
    lida = models.BooleanField(default=False)
    data_criacao = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-data_criacao']
        verbose_name = 'Notificação do Sistema'
        verbose_name_plural = 'Notificações do Sistema'
    
    def __str__(self):
        return f'{self.tipo} - {self.titulo}'


class HistoricoMarcacao(models.Model):
    marcacao = models.ForeignKey(Marcacao, on_delete=models.CASCADE, related_name='historico')
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    acao = models.CharField(max_length=100)
    detalhes = models.TextField(blank=True, null=True)
    data_hora = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-data_hora']
        verbose_name = 'Histórico de Marcação'
        verbose_name_plural = 'Históricos de Marcação'
    
    def __str__(self):
        return f'{self.marcacao.codigo} - {self.acao}'


class ConfiguracaoSistema(models.Model):
    chave = models.CharField(max_length=100, unique=True)
    valor = models.TextField()
    descricao = models.TextField(blank=True, null=True)
    
    class Meta:
        verbose_name = 'Configuração do Sistema'
        verbose_name_plural = 'Configurações do Sistema'
    
    def __str__(self):
        return self.chave


class Pagamento(models.Model):
    STATUS_PAGAMENTO = [
        ('pendente', 'Pendente'),
        ('pago', 'Pago'),
        ('parcial', 'Pago Parcialmente'),
        ('cancelado', 'Cancelado'),
    ]
    
    marcacao = models.ForeignKey(Marcacao, on_delete=models.CASCADE, related_name='pagamentos')
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    forma_pagamento = models.CharField(max_length=50)
    comprovante = models.FileField(upload_to='comprovantes/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_PAGAMENTO, default='pendente')
    data_pagamento = models.DateField(null=True, blank=True)
    observacoes = models.TextField(blank=True, null=True)
    data_criacao = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-data_criacao']
        verbose_name = 'Pagamento'
        verbose_name_plural = 'Pagamentos'
    
    def __str__(self):
        return f'Pagamento - {self.marcacao.codigo}'