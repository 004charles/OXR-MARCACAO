# sistema/forms.py
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from .models import Cliente, Marcacao, TipoServico, Funcionario
from django.contrib.auth.models import User

class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Usuário'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Senha'})
    )

class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nome', 'telefone', 'email', 'bi_passaporte', 'endereco', 'tipo', 'observacoes']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome completo'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Telefone'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'E-mail'}),
            'bi_passaporte': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'BI/Passaporte'}),
            'endereco': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Endereço completo', 'rows': 2}),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'observacoes': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Observações sobre o cliente', 'rows': 3}),
        }

class MarcacaoForm(forms.ModelForm):
    class Meta:
        model = Marcacao
        fields = [
            'cliente', 'tipo_servico', 'funcionario', 'data_marcacao', 
            'hora_marcacao', 'origem', 'destino', 'valor', 'observacoes',
            'observacoes_importantes', 'status', 'prioridade',
            'notificar_cliente', 'notificar_funcionario'
        ]
        widgets = {
            'cliente': forms.Select(attrs={'class': 'form-control'}),
            'tipo_servico': forms.Select(attrs={'class': 'form-control'}),
            'funcionario': forms.Select(attrs={'class': 'form-control'}),
            'data_marcacao': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'hora_marcacao': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'origem': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Local de origem'}),
            'destino': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Local de destino'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '100'}),
            'observacoes': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Observações gerais', 'rows': 3}),
            'observacoes_importantes': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Alertas importantes sobre este cliente', 'rows': 2}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'prioridade': forms.Select(attrs={'class': 'form-control'}),
            'notificar_cliente': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notificar_funcionario': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        funcionario = cleaned_data.get('funcionario')
        data_marcacao = cleaned_data.get('data_marcacao')
        hora_marcacao = cleaned_data.get('hora_marcacao')
        marcacao_id = self.instance.id if self.instance else None
        
        if funcionario and data_marcacao and hora_marcacao:
            # Verifica se funcionário tem disponibilidade nesse horário
            conflito = Marcacao.objects.filter(
                funcionario=funcionario,
                data_marcacao=data_marcacao,
                hora_marcacao=hora_marcacao,
                status__in=['pendente', 'confirmado', 'em_andamento']
            ).exclude(id=marcacao_id).exists()
            
            if conflito:
                raise ValidationError(f"Funcionário {funcionario.nome} já tem uma marcação agendada para este horário!")
        
        return cleaned_data

class TipoServicoForm(forms.ModelForm):
    class Meta:
        model = TipoServico
        fields = ['nome', 'descricao', 'preco_base', 'duracao_estimada', 'ativo']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do serviço'}),
            'descricao': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Descrição do serviço', 'rows': 3}),
            'preco_base': forms.NumberInput(attrs={'class': 'form-control', 'step': '100'}),
            'duracao_estimada': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class FuncionarioForm(forms.ModelForm):
    usuario = forms.ModelChoiceField(
        queryset=User.objects.filter(funcionario__isnull=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = Funcionario
        fields = ['usuario', 'nome', 'telefone', 'email', 'especialidade', 'cor_agenda', 
                 'disponivel', 'status', 'horario_trabalho_inicio', 'horario_trabalho_fim', 'observacoes']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome completo'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Telefone'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'E-mail'}),
            'especialidade': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Especialidade'}),
            'cor_agenda': forms.TextInput(attrs={'class': 'form-control', 'type': 'color'}),
            'disponivel': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'horario_trabalho_inicio': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'horario_trabalho_fim': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'observacoes': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Observações', 'rows': 3}),
        }
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        instance_id = self.instance.id if self.instance else None
        
        if email:
            # Verifica se email já está em uso por outro funcionário
            queryset = Funcionario.objects.filter(email=email)
            if instance_id:
                queryset = queryset.exclude(id=instance_id)
            
            if queryset.exists():
                raise ValidationError("Este e-mail já está cadastrado para outro funcionário.")
        
        return email

class FiltroMarcacaoForm(forms.Form):
    data_inicio = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    data_fim = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'Todos os status')] + Marcacao.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    funcionario = forms.ModelChoiceField(
        queryset=Funcionario.objects.filter(disponivel=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    prioridade = forms.ChoiceField(
        required=False,
        choices=[('', 'Todas as prioridades')] + Marcacao.PRIORIDADE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

class FiltroRelatorioForm(forms.Form):
    PERIODO_CHOICES = [
        ('hoje', 'Hoje'),
        ('semana', 'Esta semana'),
        ('mes', 'Este mês'),
        ('personalizado', 'Personalizado'),
    ]
    
    periodo = forms.ChoiceField(
        choices=PERIODO_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control', 'onchange': 'toggleCustomDate()'})
    )
    data_inicio = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    data_fim = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    agrupar_por = forms.ChoiceField(
        choices=[
            ('dia', 'Dia'),
            ('semana', 'Semana'),
            ('mes', 'Mês'),
            ('funcionario', 'Funcionário'),
            ('servico', 'Serviço'),
            ('cliente', 'Cliente'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )