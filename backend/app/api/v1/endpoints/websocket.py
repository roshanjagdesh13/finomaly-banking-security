"""
WebSocket Endpoints
Real-time monitoring and notification endpoints
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Optional
import json

from app.core.dependencies import get_current_user_ws
from app.models.user import User
from app.websocket.connection_manager import manager
from app.websocket.handlers import message_handler


router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None),
):
    """
    WebSocket endpoint for real-time updates
    
    Clients should connect with authentication token as query parameter:
    ws://localhost:8000/api/v1/ws?token=<jwt_token>
    
    Available channels:
    - alerts: Real-time fraud alerts
    - transactions: Transaction processing updates
    - investigations: Investigation updates
    - system: System-wide notifications
    - user:{user_id}: Personal notifications
    - investigation:{investigation_id}: Specific investigation updates
    
    Message format:
    {
        "type": "subscribe|unsubscribe|ping",
        "channel": "channel_name",
        ...
    }
    """
    # Validate token and get user
    try:
        # For now, accept connection without token for development
        # In production, uncomment the validation below
        
        # user = await get_current_user_ws(token)
        # user_id = str(user.user_id)
        
        # Development: use token as user_id or default
        user_id = token if token else "anonymous"
        
    except Exception as e:
        await websocket.close(code=1008, reason=f"Authentication failed: {str(e)}")
        return
    
    # Connect
    connected = await manager.connect(websocket, user_id)
    if not connected:
        return
    
    try:
        # Send welcome message
        await websocket.send_text(json.dumps({
            'type': 'connected',
            'user_id': user_id,
            'message': 'Connected to BankShield AI WebSocket',
            'available_channels': [
                'alerts',
                'transactions',
                'investigations',
                'system',
                f'user:{user_id}'
            ]
        }))
        
        # Message loop
        while True:
            # Receive message
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await message_handler.handle_message(websocket, user_id, message)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    'type': 'error',
                    'error': 'Invalid JSON format'
                }))
            except Exception as e:
                await websocket.send_text(json.dumps({
                    'type': 'error',
                    'error': str(e)
                }))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)


@router.get("/ws/stats")
async def websocket_stats(
    current_user: User = Depends(get_current_user_ws)
):
    """
    Get WebSocket connection statistics
    Requires authentication
    """
    return manager.get_stats()
