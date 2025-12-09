import json
from channels.generic.websocket import AsyncWebsocketConsumer
import asyncio
from django.contrib.auth.models import AnonymousUser

class DashboardConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Aceita TODAS as conexões (mesmo não autenticadas) para teste
        await self.accept()
        
        # Adiciona a um grupo geral
        await self.channel_layer.group_add("dashboard", self.channel_name)
        
        print(f"WebSocket conectado: {self.channel_name}")
        
        # Envia uma mensagem de boas-vindas
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Conectado com sucesso!'
        }))

    async def disconnect(self, close_code):
        print(f"WebSocket desconectado: {self.channel_name}")
        await self.channel_layer.group_discard("dashboard", self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        action = data.get('action', '')
        
        print(f"Mensagem recebida: {action}")
        
        if action == 'ping':
            await self.send(text_data=json.dumps({
                'type': 'pong',
                'timestamp': 'now'
            }))

class MarcacoesConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()
        await self.channel_layer.group_add("marcacoes", self.channel_name)
        print(f"MarcacoesConsumer conectado: {self.channel_name}")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("marcacoes", self.channel_name)

class NotificacoesConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()
        await self.channel_layer.group_add("notificacoes", self.channel_name)
        print(f"NotificacoesConsumer conectado: {self.channel_name}")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("notificacoes", self.channel_name)