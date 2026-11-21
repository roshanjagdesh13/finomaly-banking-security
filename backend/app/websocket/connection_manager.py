"""
WebSocket Connection Manager
Manages WebSocket connections and real-time message broadcasting
"""
from typing import Dict, List, Set
from fastapi import WebSocket, WebSocketDisconnect
from datetime import datetime
import json
import asyncio
from collections import defaultdict

from app.core.config import settings


class ConnectionManager:
    """Manage WebSocket connections for real-time updates"""
    
    def __init__(self):
        # Active connections by user_id
        self.active_connections: Dict[str, List[WebSocket]] = defaultdict(list)
        
        # Subscriptions: user_id -> set of channels
        self.subscriptions: Dict[str, Set[str]] = defaultdict(set)
        
        # Channel subscribers: channel -> set of user_ids
        self.channel_subscribers: Dict[str, Set[str]] = defaultdict(set)
        
        # Connection metadata
        self.connection_metadata: Dict[WebSocket, Dict] = {}
        
    async def connect(self, websocket: WebSocket, user_id: str, metadata: Dict = None):
        """Accept new WebSocket connection"""
        await websocket.accept()
        
        # Check connection limit per user
        if len(self.active_connections[user_id]) >= settings.WEBSOCKET_MAX_CONNECTIONS_PER_USER:
            await websocket.close(code=1008, reason="Maximum connections exceeded")
            return False
        
        self.active_connections[user_id].append(websocket)
        
        # Store metadata
        self.connection_metadata[websocket] = {
            'user_id': user_id,
            'connected_at': datetime.now(),
            'metadata': metadata or {}
        }
        
        print(f"✓ WebSocket connected: user={user_id}, total={len(self.active_connections[user_id])}")
        
        return True
    
    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        if websocket not in self.connection_metadata:
            return
        
        user_id = self.connection_metadata[websocket]['user_id']
        
        # Remove from active connections
        if websocket in self.active_connections[user_id]:
            self.active_connections[user_id].remove(websocket)
        
        # Clean up empty lists
        if not self.active_connections[user_id]:
            del self.active_connections[user_id]
        
        # Unsubscribe from all channels
        for channel in list(self.subscriptions[user_id]):
            self.unsubscribe(user_id, channel)
        
        # Remove metadata
        del self.connection_metadata[websocket]
        
        print(f"✓ WebSocket disconnected: user={user_id}")
    
    def subscribe(self, user_id: str, channel: str):
        """Subscribe user to a channel"""
        self.subscriptions[user_id].add(channel)
        self.channel_subscribers[channel].add(user_id)
        print(f"✓ Subscribed: user={user_id}, channel={channel}")
    
    def unsubscribe(self, user_id: str, channel: str):
        """Unsubscribe user from a channel"""
        self.subscriptions[user_id].discard(channel)
        self.channel_subscribers[channel].discard(user_id)
        
        # Clean up empty channel
        if not self.channel_subscribers[channel]:
            del self.channel_subscribers[channel]
    
    async def send_personal_message(self, message: Dict, user_id: str):
        """Send message to specific user (all their connections)"""
        if user_id not in self.active_connections:
            return
        
        message_json = json.dumps(message)
        disconnected = []
        
        for websocket in self.active_connections[user_id]:
            try:
                await websocket.send_text(message_json)
            except Exception as e:
                print(f"Error sending to user {user_id}: {e}")
                disconnected.append(websocket)
        
        # Clean up disconnected sockets
        for ws in disconnected:
            self.disconnect(ws)
    
    async def broadcast_to_channel(self, message: Dict, channel: str):
        """Broadcast message to all subscribers of a channel"""
        if channel not in self.channel_subscribers:
            return
        
        message_json = json.dumps(message)
        subscriber_ids = list(self.channel_subscribers[channel])
        
        for user_id in subscriber_ids:
            if user_id not in self.active_connections:
                continue
            
            disconnected = []
            for websocket in self.active_connections[user_id]:
                try:
                    await websocket.send_text(message_json)
                except Exception as e:
                    print(f"Error broadcasting to user {user_id}: {e}")
                    disconnected.append(websocket)
            
            # Clean up disconnected sockets
            for ws in disconnected:
                self.disconnect(ws)
    
    async def broadcast_to_all(self, message: Dict):
        """Broadcast message to all connected users"""
        message_json = json.dumps(message)
        
        for user_id, connections in list(self.active_connections.items()):
            disconnected = []
            for websocket in connections:
                try:
                    await websocket.send_text(message_json)
                except Exception as e:
                    print(f"Error broadcasting to user {user_id}: {e}")
                    disconnected.append(websocket)
            
            # Clean up disconnected sockets
            for ws in disconnected:
                self.disconnect(ws)
    
    def get_stats(self) -> Dict:
        """Get connection statistics"""
        total_connections = sum(len(conns) for conns in self.active_connections.values())
        
        return {
            'total_connections': total_connections,
            'total_users': len(self.active_connections),
            'total_channels': len(self.channel_subscribers),
            'channels': {
                channel: len(subscribers)
                for channel, subscribers in self.channel_subscribers.items()
            }
        }
    
    async def send_heartbeat(self):
        """Send heartbeat to all connections"""
        heartbeat_message = {
            'type': 'heartbeat',
            'timestamp': datetime.now().isoformat()
        }
        await self.broadcast_to_all(heartbeat_message)


# Global connection manager instance
manager = ConnectionManager()


async def heartbeat_loop():
    """Background task to send periodic heartbeats"""
    while True:
        await asyncio.sleep(settings.WEBSOCKET_HEARTBEAT_INTERVAL_SECONDS)
        try:
            await manager.send_heartbeat()
        except Exception as e:
            print(f"Error in heartbeat loop: {e}")
