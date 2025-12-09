# sistema/forms.py
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import Cliente, Marcacao, TipoServico

class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Usuário',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Digite seu usuário'})
    )
    password = forms.CharField(
        label='Senha',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Digite sua senha'})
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
            'endereco': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Endereço completo'}),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'observacoes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Observações'}),
        }

class MarcacaoForm(forms.ModelForm):
    class Meta:
        model = Marcacao
        fields = ['cliente', 'tipo_servico', 'data_marcacao', 'hora_marcacao', 
                  'origem', 'destino', 'valor', 'observacoes', 'status']
        widgets = {
            'cliente': forms.Select(attrs={'class': 'form-control'}),
            'tipo_servico': forms.Select(attrs={'class': 'form-control'}),
            'data_marcacao': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'hora_marcacao': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'origem': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Origem'}),
            'destino': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Destino'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Valor'}),
            'observacoes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Observações'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

class TipoServicoForm(forms.ModelForm):
    class Meta:
        model = TipoServico
        fields = ['nome', 'descricao', 'preco_base', 'duracao_estimada', 'ativo']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do serviço'}),
            'descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descrição'}),
            'preco_base': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Preço base'}),
            'duracao_estimada': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Duração em horas'}),
            'ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }