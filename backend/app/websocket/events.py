"""
WebSocket Event Broadcasters
Functions to broadcast specific events to connected clients
"""
from typing import Dict, Any, Optional
from datetime import datetime

from app.websocket.connection_manager import manager


async def broadcast_alert_created(alert_data: Dict[str, Any]):
    """Broadcast new fraud alert to subscribers"""
    message = {
        'type': 'alert_created',
        'data': alert_data,
        'timestamp': datetime.now().isoformat()
    }
    await manager.broadcast_to_channel(message, 'alerts')


async def broadcast_alert_updated(alert_id: str, updates: Dict[str, Any]):
    """Broadcast alert update"""
    message = {
        'type': 'alert_updated',
        'alert_id': alert_id,
        'updates': updates,
        'timestamp': datetime.now().isoformat()
    }
    await manager.broadcast_to_channel(message, 'alerts')


async def broadcast_alert_assigned(alert_id: str, assigned_to_id: str, assigned_by_id: str):
    """Broadcast alert assignment"""
    message = {
        'type': 'alert_assigned',
        'alert_id': alert_id,
        'assigned_to_id': assigned_to_id,
        'assigned_by_id': assigned_by_id,
        'timestamp': datetime.now().isoformat()
    }
    
    # Broadcast to alerts channel
    await manager.broadcast_to_channel(message, 'alerts')
    
    # Send personal notification to assigned user
    await manager.send_personal_message(message, assigned_to_id)


async def broadcast_transaction_processed(transaction_data: Dict[str, Any]):
    """Broadcast transaction processing result"""
    message = {
        'type': 'transaction_processed',
        'data': transaction_data,
        'timestamp': datetime.now().isoformat()
    }
    await manager.broadcast_to_channel(message, 'transactions')


async def broadcast_investigation_created(investigation_data: Dict[str, Any]):
    """Broadcast new investigation"""
    message = {
        'type': 'investigation_created',
        'data': investigation_data,
        'timestamp': datetime.now().isoformat()
    }
    await manager.broadcast_to_channel(message, 'investigations')


async def broadcast_investigation_updated(
    investigation_id: str,
    updates: Dict[str, Any],
    updated_by_id: Optional[str] = None
):
    """Broadcast investigation update"""
    message = {
        'type': 'investigation_updated',
        'investigation_id': investigation_id,
        'updates': updates,
        'updated_by_id': updated_by_id,
        'timestamp': datetime.now().isoformat()
    }
    
    # Broadcast to general investigations channel
    await manager.broadcast_to_channel(message, 'investigations')
    
    # Broadcast to specific investigation channel
    await manager.broadcast_to_channel(message, f'investigation:{investigation_id}')


async def broadcast_investigation_note_added(
    investigation_id: str,
    note_data: Dict[str, Any]
):
    """Broadcast new investigation note"""
    message = {
        'type': 'investigation_note_added',
        'investigation_id': investigation_id,
        'note': note_data,
        'timestamp': datetime.now().isoformat()
    }
    
    await manager.broadcast_to_channel(message, f'investigation:{investigation_id}')


async def broadcast_system_notification(
    notification_type: str,
    message_text: str,
    severity: str = 'info',
    data: Optional[Dict] = None
):
    """Broadcast system-wide notification"""
    message = {
        'type': 'system_notification',
        'notification_type': notification_type,
        'message': message_text,
        'severity': severity,
        'data': data or {},
        'timestamp': datetime.now().isoformat()
    }
    await manager.broadcast_to_channel(message, 'system')


async def send_user_notification(
    user_id: str,
    notification_type: str,
    message_text: str,
    data: Optional[Dict] = None
):
    """Send notification to specific user"""
    message = {
        'type': 'user_notification',
        'notification_type': notification_type,
        'message': message_text,
        'data': data or {},
        'timestamp': datetime.now().isoformat()
    }
    await manager.send_personal_message(message, user_id)


async def broadcast_risk_score_updated(
    transaction_id: str,
    risk_score: float,
    risk_level: str,
    risk_factors: list
):
    """Broadcast risk score update"""
    message = {
        'type': 'risk_score_updated',
        'transaction_id': transaction_id,
        'risk_score': risk_score,
        'risk_level': risk_level,
        'risk_factors': risk_factors,
        'timestamp': datetime.now().isoformat()
    }
    await manager.broadcast_to_channel(message, 'transactions')
