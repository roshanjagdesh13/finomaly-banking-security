"""
Analytics and Maintenance Background Tasks
Report generation, data cleanup, and system maintenance
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any

from sqlalchemy import select, delete, and_

from app.workers.celery_app import celery_app
from app.core.database import async_session_maker
from app.models.system import RefreshToken, IdempotencyRecord
from app.models.audit import AuditLog


@celery_app.task(name='app.workers.analytics_tasks.generate_daily_fraud_report')
def generate_daily_fraud_report():
    """
    Generate comprehensive daily fraud report
    
    Returns:
        Report data and statistics
    """
    async def _process():
        from app.models.transaction import Transaction
        from app.models.fraud import FraudAlert
        from sqlalchemy import func
        
        async with async_session_maker() as session:
            # Calculate date range (previous day)
            end_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            start_date = end_date - timedelta(days=1)
            
            # Transaction statistics
            txn_result = await session.execute(
                select(
                    func.count(Transaction.transaction_id).label('total'),
                    func.sum(Transaction.amount).label('total_amount'),
                    func.count(
                        func.nullif(Transaction.is_fraudulent, False)
                    ).label('fraud_count')
                ).where(
                    and_(
                        Transaction.transaction_timestamp >= start_date,
                        Transaction.transaction_timestamp < end_date
                    )
                )
            )
            txn_stats = txn_result.first()
            
            # Alert statistics
            alert_result = await session.execute(
                select(
                    func.count(FraudAlert.alert_id).label('total'),
                    FraudAlert.severity
                ).where(
                    and_(
                        FraudAlert.created_at >= start_date,
                        FraudAlert.created_at < end_date
                    )
                ).group_by(FraudAlert.severity)
            )
            alert_rows = alert_result.all()
            
            report = {
                'date': start_date.date().isoformat(),
                'generated_at': datetime.utcnow().isoformat(),
                'transactions': {
                    'total': txn_stats.total or 0,
                    'total_amount': float(txn_stats.total_amount or 0),
                    'fraud_count': txn_stats.fraud_count or 0,
                    'fraud_rate': (txn_stats.fraud_count / txn_stats.total * 100) if txn_stats.total else 0
                },
                'alerts': {
                    'total': sum(row.total for row in alert_rows),
                    'by_severity': {row.severity: row.total for row in alert_rows}
                }
            }
            
            # Save report (could store in database or file)
            print(f"Daily Report Generated: {report}")
            
            return report
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.analytics_tasks.cleanup_expired_tokens')
def cleanup_expired_tokens():
    """
    Remove expired refresh tokens from database
    Runs daily to keep token table clean
    """
    async def _process():
        async with async_session_maker() as session:
            # Delete expired tokens
            result = await session.execute(
                delete(RefreshToken).where(
                    RefreshToken.expires_at < datetime.utcnow()
                )
            )
            
            deleted_count = result.rowcount
            await session.commit()
            
            return {
                'deleted_count': deleted_count,
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.analytics_tasks.cleanup_old_idempotency_records')
def cleanup_old_idempotency_records(days: int = 7):
    """
    Remove old idempotency records
    
    Args:
        days: Number of days to keep records
    """
    async def _process():
        async with async_session_maker() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            result = await session.execute(
                delete(IdempotencyRecord).where(
                    IdempotencyRecord.created_at < cutoff_date
                )
            )
            
            deleted_count = result.rowcount
            await session.commit()
            
            return {
                'deleted_count': deleted_count,
                'cutoff_date': cutoff_date.isoformat(),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.analytics_tasks.archive_old_audit_logs')
def archive_old_audit_logs(days: int = 365):
    """
    Archive old audit logs
    
    Args:
        days: Number of days to keep in main table
    """
    async def _process():
        async with async_session_maker() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Get old logs
            result = await session.execute(
                select(AuditLog).where(
                    AuditLog.created_at < cutoff_date
                )
            )
            old_logs = result.scalars().all()
            
            # In production, archive to separate storage
            # For now, just count them
            archive_count = len(old_logs)
            
            # Optionally delete from main table after archiving
            # await session.execute(
            #     delete(AuditLog).where(AuditLog.created_at < cutoff_date)
            # )
            # await session.commit()
            
            return {
                'archived_count': archive_count,
                'cutoff_date': cutoff_date.isoformat(),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.analytics_tasks.calculate_fraud_trends')
def calculate_fraud_trends(days: int = 30):
    """
    Calculate fraud trends and patterns
    
    Args:
        days: Number of days to analyze
    """
    async def _process():
        from app.models.transaction import Transaction
        from app.models.fraud import FraudAlert
        from sqlalchemy import func
        
        async with async_session_maker() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Daily fraud counts
            daily_fraud = await session.execute(
                select(
                    func.date_trunc('day', Transaction.transaction_timestamp).label('date'),
                    func.count(Transaction.transaction_id).label('total'),
                    func.count(
                        func.nullif(Transaction.is_fraudulent, False)
                    ).label('fraud_count')
                ).where(
                    Transaction.transaction_timestamp >= cutoff_date
                ).group_by('date').order_by('date')
            )
            daily_rows = daily_fraud.all()
            
            trends = [
                {
                    'date': row.date.date().isoformat(),
                    'total_transactions': row.total,
                    'fraud_count': row.fraud_count,
                    'fraud_rate': (row.fraud_count / row.total * 100) if row.total > 0 else 0
                }
                for row in daily_rows
            ]
            
            # Calculate trend direction
            if len(trends) >= 2:
                recent_rate = sum(t['fraud_rate'] for t in trends[-7:]) / 7
                previous_rate = sum(t['fraud_rate'] for t in trends[-14:-7]) / 7 if len(trends) >= 14 else recent_rate
                trend_direction = 'increasing' if recent_rate > previous_rate else 'decreasing'
            else:
                trend_direction = 'stable'
            
            return {
                'period_days': days,
                'trend_direction': trend_direction,
                'daily_trends': trends,
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.analytics_tasks.export_compliance_report')
def export_compliance_report(start_date: str, end_date: str, format: str = 'json'):
    """
    Export compliance report for auditing
    
    Args:
        start_date: Start date (ISO format)
        end_date: End date (ISO format)
        format: Export format (json, csv)
    """
    async def _process():
        from app.models.transaction import Transaction
        from app.models.fraud import FraudAlert
        from app.models.investigation import Investigation
        
        async with async_session_maker() as session:
            start = datetime.fromisoformat(start_date)
            end = datetime.fromisoformat(end_date)
            
            # Get all relevant records
            transactions = await session.execute(
                select(Transaction).where(
                    and_(
                        Transaction.transaction_timestamp >= start,
                        Transaction.transaction_timestamp <= end
                    )
                )
            )
            txn_list = transactions.scalars().all()
            
            alerts = await session.execute(
                select(FraudAlert).where(
                    and_(
                        FraudAlert.created_at >= start,
                        FraudAlert.created_at <= end
                    )
                )
            )
            alert_list = alerts.scalars().all()
            
            investigations = await session.execute(
                select(Investigation).where(
                    and_(
                        Investigation.created_at >= start,
                        Investigation.created_at <= end
                    )
                )
            )
            investigation_list = investigations.scalars().all()
            
            report = {
                'report_type': 'compliance',
                'period': {
                    'start': start_date,
                    'end': end_date
                },
                'generated_at': datetime.utcnow().isoformat(),
                'summary': {
                    'total_transactions': len(txn_list),
                    'total_alerts': len(alert_list),
                    'total_investigations': len(investigation_list)
                },
                'transactions': [
                    {
                        'id': t.transaction_id,
                        'amount': float(t.amount),
                        'timestamp': t.transaction_timestamp.isoformat(),
                        'is_fraudulent': t.is_fraudulent
                    }
                    for t in txn_list
                ],
                'alerts': [
                    {
                        'id': a.alert_id,
                        'severity': a.severity,
                        'status': a.status,
                        'created_at': a.created_at.isoformat()
                    }
                    for a in alert_list
                ]
            }
            
            # In production, save to file or secure storage
            return report
    
    return asyncio.run(_process())
