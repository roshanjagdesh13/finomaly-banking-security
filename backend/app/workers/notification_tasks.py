"""
Notification Background Tasks
Email notifications, alerts, and user communications
"""
import asyncio
from datetime import datetime
from typing import Dict, Any, List

from app.workers.celery_app import celery_app
from app.core.config import settings
from app.websocket.events import send_user_notification, broadcast_system_notification


@celery_app.task(name='app.workers.notification_tasks.send_alert_notification')
def send_alert_notification(user_id: str, alert_data: Dict[str, Any]):
    """
    Send notification to user about new fraud alert
    
    Args:
        user_id: User ID to notify
        alert_data: Alert information
    """
    async def _process():
        # Send WebSocket notification
        await send_user_notification(
            user_id=user_id,
            notification_type='new_alert',
            message_text=f"New {alert_data.get('severity')} fraud alert assigned to you",
            data=alert_data
        )
        
        # Send email if enabled
        if settings.EMAIL_ENABLED:
            await send_email_notification(
                to_email=alert_data.get('assigned_to_email'),
                subject=f"New Fraud Alert: {alert_data.get('severity').upper()}",
                body=format_alert_email(alert_data)
            )
        
        return {
            'status': 'sent',
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.notification_tasks.send_investigation_update')
def send_investigation_update(user_ids: List[str], investigation_data: Dict[str, Any]):
    """
    Notify users about investigation updates
    
    Args:
        user_ids: List of user IDs to notify
        investigation_data: Investigation information
    """
    async def _process():
        for user_id in user_ids:
            await send_user_notification(
                user_id=user_id,
                notification_type='investigation_update',
                message_text=f"Investigation {investigation_data.get('investigation_id')} updated",
                data=investigation_data
            )
        
        return {
            'status': 'sent',
            'recipients': len(user_ids),
            'timestamp': datetime.utcnow().isoformat()
        }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.notification_tasks.send_daily_summary')
def send_daily_summary(user_email: str, summary_data: Dict[str, Any]):
    """
    Send daily fraud detection summary to user
    
    Args:
        user_email: Recipient email address
        summary_data: Summary statistics
    """
    if not settings.EMAIL_ENABLED:
        return {'status': 'skipped', 'reason': 'Email not enabled'}
    
    async def _process():
        await send_email_notification(
            to_email=user_email,
            subject=f"Finomaly - Daily Fraud Summary {datetime.utcnow().date()}",
            body=format_daily_summary_email(summary_data)
        )
        
        return {
            'status': 'sent',
            'recipient': user_email,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.notification_tasks.send_system_alert')
def send_system_alert(severity: str, message: str, data: Dict = None):
    """
    Send system-wide notification
    
    Args:
        severity: Alert severity (info, warning, error, critical)
        message: Alert message
        data: Additional data
    """
    async def _process():
        await broadcast_system_notification(
            notification_type='system_alert',
            message_text=message,
            severity=severity,
            data=data or {}
        )
        
        return {
            'status': 'broadcast',
            'severity': severity,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    return asyncio.run(_process())


async def send_email_notification(to_email: str, subject: str, body: str):
    """
    Send email notification (placeholder implementation)
    
    Args:
        to_email: Recipient email
        subject: Email subject
        body: Email body (HTML or plain text)
    """
    # Placeholder - would integrate with actual email service
    # (SendGrid, AWS SES, SMTP, etc.)
    print(f"[EMAIL] To: {to_email}")
    print(f"[EMAIL] Subject: {subject}")
    print(f"[EMAIL] Body: {body[:100]}...")
    
    # In production, implement actual email sending:
    # import aiosmtplib
    # from email.mime.text import MIMEText
    # from email.mime.multipart import MIMEMultipart
    # ...
    
    return True


def format_alert_email(alert_data: Dict[str, Any]) -> str:
    """Format fraud alert as email body"""
    return f"""
    <html>
    <body>
        <h2>New Fraud Alert</h2>
        <p><strong>Severity:</strong> {alert_data.get('severity', 'Unknown').upper()}</p>
        <p><strong>Transaction ID:</strong> {alert_data.get('transaction_id')}</p>
        <p><strong>Amount:</strong> ${alert_data.get('amount', 0):.2f}</p>
        <p><strong>Risk Score:</strong> {alert_data.get('risk_score', 0)}/100</p>
        <p><strong>Description:</strong> {alert_data.get('description')}</p>
        <p><strong>Created:</strong> {alert_data.get('created_at')}</p>
        
        <p>Please review this alert in the Finomaly platform.</p>
        
        <p><a href="{settings.CORS_ORIGINS[0]}/alerts/{alert_data.get('alert_id')}">View Alert</a></p>
    </body>
    </html>
    """


def format_daily_summary_email(summary_data: Dict[str, Any]) -> str:
    """Format daily summary as email body"""
    txn_data = summary_data.get('transactions', {})
    alert_data = summary_data.get('alerts', {})
    
    return f"""
    <html>
    <body>
        <h2>Finomaly - Daily Fraud Summary</h2>
        <p><strong>Date:</strong> {datetime.utcnow().date()}</p>
        
        <h3>Transaction Statistics</h3>
        <ul>
            <li>Total Transactions: {txn_data.get('total_count', 0):,}</li>
            <li>Total Amount: ${txn_data.get('total_amount', 0):,.2f}</li>
            <li>Fraud Cases Detected: {txn_data.get('fraud_count', 0)}</li>
            <li>Fraud Rate: {txn_data.get('fraud_rate', 0):.2f}%</li>
        </ul>
        
        <h3>Alert Statistics</h3>
        <ul>
            <li>Total Alerts: {alert_data.get('total', 0)}</li>
            <li>Critical: {alert_data.get('by_severity', {}).get('critical', 0)}</li>
            <li>High: {alert_data.get('by_severity', {}).get('high', 0)}</li>
            <li>Open Alerts: {alert_data.get('by_status', {}).get('open', 0)}</li>
        </ul>
        
        <p><a href="{settings.CORS_ORIGINS[0]}/dashboard">View Dashboard</a></p>
    </body>
    </html>
    """


@celery_app.task(name='app.workers.notification_tasks.batch_send_notifications')
def batch_send_notifications(notifications: List[Dict[str, Any]]):
    """
    Send multiple notifications in batch
    
    Args:
        notifications: List of notification dictionaries
    """
    async def _process():
        results = []
        
        for notification in notifications:
            try:
                if notification['type'] == 'alert':
                    await send_user_notification(
                        user_id=notification['user_id'],
                        notification_type='alert',
                        message_text=notification['message'],
                        data=notification.get('data', {})
                    )
                    results.append({'user_id': notification['user_id'], 'status': 'sent'})
                    
            except Exception as e:
                results.append({'user_id': notification.get('user_id'), 'status': 'failed', 'error': str(e)})
        
        return {
            'total': len(notifications),
            'sent': sum(1 for r in results if r['status'] == 'sent'),
            'failed': sum(1 for r in results if r['status'] == 'failed'),
            'results': results
        }
    
    return asyncio.run(_process())
