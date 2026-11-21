"""
WebSocket Message Handlers
Handle incoming WebSocket messages and route them appropriately
"""
from typing import Dict, Any
from datetime import datetime
import json

from app.websocket.connection_manager import manager


class MessageHandler:
    """Handle WebSocket messages"""
    
    async def handle_message(self, websocket, user_id: str, message: Dict[str, Any]):
        """Route message to appropriate handler"""
        message_type = message.get('type')
        
        handlers = {
            'subscribe': self.handle_subscribe,
            'unsubscribe': self.handle_unsubscribe,
            'ping': self.handle_ping,
            'get_stats': self.handle_get_stats,
        }
        
        handler = handlers.get(message_type)
        if handler:
            await handler(websocket, user_id, message)
        else:
            await self.send_error(websocket, f"Unknown message type: {message_type}")
    
    async def handle_subscribe(self, websocket, user_id: str, message: Dict):
        """Handle subscription to channels"""
        channel = message.get('channel')
        
        if not channel:
            await self.send_error(websocket, "Channel name is required")
            return
        
        # Validate channel access (could add role-based checks here)
        valid_channels = [
            'alerts',
            'transactions',
            'investigations',
            'system',
            f'user:{user_id}'  # Personal channel
        ]
        
        if channel not in valid_channels and not channel.startswith('investigation:'):
            await self.send_error(websocket, f"Invalid channel: {channel}")
            return
        
        manager.subscribe(user_id, channel)
        
        await self.send_response(websocket, {
            'type': 'subscribed',
            'channel': channel,
            'timestamp': datetime.now().isoformat()
        })
    
    async def handle_unsubscribe(self, websocket, user_id: str, message: Dict):
        """Handle unsubscription from channels"""
        channel = message.get('channel')
        
        if not channel:
            await self.send_error(websocket, "Channel name is required")
            return
        
        manager.unsubscribe(user_id, channel)
        
        await self.send_response(websocket, {
            'type': 'unsubscribed',
            'channel': channel,
            'timestamp': datetime.now().isoformat()
        })
    
    async def handle_ping(self, websocket, user_id: str, message: Dict):
        """Handle ping message"""
        await self.send_response(websocket, {
            'type': 'pong',
            'timestamp': datetime.now().isoformat()
        })
    
    async def handle_get_stats(self, websocket, user_id: str, message: Dict):
        """Handle stats request"""
        stats = manager.get_stats()
        
        await self.send_response(websocket, {
            'type': 'stats',
            'data': stats,
            'timestamp': datetime.now().isoformat()
        })
    
    async def send_response(self, websocket, data: Dict):
        """Send response message"""
        await websocket.send_text(json.dumps(data))
    
    async def send_error(self, websocket, error_message: str):
        """Send error message"""
        await websocket.send_text(json.dumps({
            'type': 'error',
            'error': error_message,
            'timestamp': datetime.now().isoformat()
        }))


# Global handler instance
message_handler = MessageHandler()
