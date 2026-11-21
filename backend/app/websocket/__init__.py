"""
WebSocket Module
Real-time communication and event broadcasting
"""
from app.websocket.connection_manager import manager, ConnectionManager
from app.websocket.handlers import message_handler, MessageHandler
from app.websocket import events

__all__ = [
    'manager',
    'ConnectionManager',
    'message_handler',
    'MessageHandler',
    'events',
]
