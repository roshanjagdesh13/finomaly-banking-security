"""
Fraud Detection Background Tasks
Async processing for fraud detection, risk scoring, and alert management
"""
import asyncio
from typing import Dict, Any
from datetime import datetime, timedelta

from celery import Task
from sqlalchemy import select, and_

from app.workers.celery_app import celery_app
from app.core.database import async_session_maker, close_db
from app.core.config import settings
from app.ml.inference import ml_inference_service
from app.models.transaction import Transaction
from app.models.fraud import FraudAlert, RiskAssessment
from app.fraud_detection.fraud_service import FraudDetectionService
from app.websocket.events import (
    broadcast_alert_created,
    broadcast_risk_score_updated,
)


class DatabaseTask(Task):
    """Base task with database session management"""
    _session = None

    def after_return(self, *args, **kwargs):
        """Clean up after task completion"""
        if self._session is not None:
            asyncio.run(self._session.close())


@celery_app.task(base=DatabaseTask, bind=True, name='app.workers.fraud_tasks.process_transaction_fraud_check')
def process_transaction_fraud_check(self, transaction_id: str):
    """
    Background fraud detection for a transaction
    
    Args:
        transaction_id: UUID of transaction to analyze
        
    Returns:
        Dictionary with fraud check results
    """
    async def _process():
        async with async_session_maker() as session:
            # Get transaction
            result = await session.execute(
                select(Transaction).where(Transaction.transaction_id == transaction_id)
            )
            transaction = result.scalar_one_or_none()
            
            if not transaction:
                return {'error': 'Transaction not found'}
            
            # Do not overwrite a recorded amount-policy result or report a
            # reassuring risk score when trained model artifacts are missing.
            if transaction.fraud_checked:
                return {"status": "already_assessed", "transaction_id": transaction_id,
                        "risk_score": transaction.risk_score, "risk_level": transaction.risk_level}
            if not settings.ML_MODELS_ENABLED or not ml_inference_service.is_available():
                return {"status": "not_assessed", "transaction_id": transaction_id,
                        "reason": "No validated model is available"}

            fraud_service = FraudDetectionService(session)
            result = await fraud_service.evaluate_transaction(transaction)
            if result.get("alert_generated"):
                await broadcast_alert_created({"alert_id": result["alert_id"],
                                               "transaction_id": transaction_id})

            # Broadcast risk score update
            await broadcast_risk_score_updated(
                transaction_id=transaction_id,
                risk_score=result['risk_score'],
                risk_level=result['risk_level'],
                risk_factors=result.get('risk_factors', [])
            )
            
            return result
    
    async def run_and_dispose():
        try:
            return await _process()
        finally:
            # This Celery entry point owns a fresh event loop per task. Dispose
            # idle asyncpg connections before that loop closes.
            await close_db()

    return asyncio.run(run_and_dispose())


@celery_app.task(name='app.workers.fraud_tasks.batch_fraud_detection')
def batch_fraud_detection(transaction_ids: list):
    """
    Process multiple transactions in batch
    
    Args:
        transaction_ids: List of transaction UUIDs
        
    Returns:
        Summary of processing results
    """
    async def _process():
        results = {
            'processed': 0,
            'alerts_created': 0,
            'high_risk': 0,
            'errors': 0
        }
        
        for txn_id in transaction_ids:
            try:
                result = await asyncio.create_task(
                    asyncio.to_thread(process_transaction_fraud_check, txn_id)
                )
                if result.get('error') or result.get('status') == 'not_assessed':
                    results['errors'] += 1
                    continue
                results['processed'] += 1
                
                if result.get('alert_generated'):
                    results['alerts_created'] += 1
                
                if result.get('risk_level') in ['high', 'critical']:
                    results['high_risk'] += 1
                    
            except Exception as e:
                results['errors'] += 1
                print(f"Error processing transaction {txn_id}: {e}")
        
        return results
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.fraud_tasks.recalculate_risk_scores')
def recalculate_risk_scores():
    """
    Periodic task to recalculate risk scores for recent transactions
    Useful for updating scores when new patterns are detected
    """
    async def _process():
        async with async_session_maker() as session:
            # Get transactions from last 24 hours that need recalculation
            cutoff_time = datetime.utcnow() - timedelta(hours=24)
            
            result = await session.execute(
                select(Transaction.transaction_id).where(
                    and_(
                        Transaction.transaction_timestamp >= cutoff_time,
                        Transaction.status == 'completed'
                    )
                )
            )
            transaction_ids = [row[0] for row in result.all()]
            
            # Process in batches
            batch_size = 100
            processed = 0
            
            for i in range(0, len(transaction_ids), batch_size):
                batch = transaction_ids[i:i + batch_size]
                batch_fraud_detection.delay(batch)
                processed += len(batch)
            
            return {
                'total_transactions': len(transaction_ids),
                'batches_queued': (len(transaction_ids) + batch_size - 1) // batch_size,
                'processed': processed
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.fraud_tasks.auto_escalate_critical_alerts')
def auto_escalate_critical_alerts():
    """
    Automatically escalate critical alerts that haven't been addressed
    Runs periodically to ensure critical alerts get attention
    """
    async def _process():
        async with async_session_maker() as session:
            # Find unassigned critical alerts older than 30 minutes
            cutoff_time = datetime.utcnow() - timedelta(minutes=30)
            
            result = await session.execute(
                select(FraudAlert).where(
                    and_(
                        FraudAlert.severity == 'critical',
                        FraudAlert.status == 'open',
                        FraudAlert.assigned_to_id.is_(None),
                        FraudAlert.created_at <= cutoff_time
                    )
                )
            )
            alerts = result.scalars().all()
            
            escalated_count = 0
            for alert in alerts:
                alert.priority = 'urgent'
                alert.escalation_level = (alert.escalation_level or 0) + 1
                alert.escalated_at = datetime.utcnow()
                escalated_count += 1
            
            await session.commit()
            
            return {
                'escalated_count': escalated_count,
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.fraud_tasks.close_false_positive_alerts')
def close_false_positive_alerts():
    """
    Automatically close alerts identified as false positives
    Based on investigation outcomes and manual reviews
    """
    async def _process():
        async with async_session_maker() as session:
            # Find alerts marked as false positive in investigations
            # This would need investigation linkage - simplified for now
            
            # Close old low-severity alerts that haven't been touched
            cutoff_time = datetime.utcnow() - timedelta(days=7)
            
            result = await session.execute(
                select(FraudAlert).where(
                    and_(
                        FraudAlert.severity == 'low',
                        FraudAlert.status == 'open',
                        FraudAlert.created_at <= cutoff_time,
                        FraudAlert.assigned_to_id.is_(None)
                    )
                )
            )
            alerts = result.scalars().all()
            
            closed_count = 0
            for alert in alerts:
                alert.status = 'closed'
                alert.resolution = 'auto_closed_low_priority'
                alert.resolved_at = datetime.utcnow()
                closed_count += 1
            
            await session.commit()
            
            return {
                'closed_count': closed_count,
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.fraud_tasks.update_fraud_statistics')
def update_fraud_statistics(timeframe_hours: int = 24):
    """
    Calculate and cache fraud statistics
    
    Args:
        timeframe_hours: Hours to look back for statistics
    """
    async def _process():
        from sqlalchemy import func
        
        async with async_session_maker() as session:
            cutoff_time = datetime.utcnow() - timedelta(hours=timeframe_hours)
            
            # Calculate statistics
            result = await session.execute(
                select(
                    func.count(Transaction.transaction_id).label('total'),
                    func.count(
                        func.nullif(Transaction.is_fraudulent, False)
                    ).label('fraud_count'),
                    func.sum(Transaction.amount).label('total_amount'),
                    func.avg(Transaction.amount).label('avg_amount')
                ).where(Transaction.transaction_timestamp >= cutoff_time)
            )
            stats = result.first()
            
            # Alert statistics
            alert_result = await session.execute(
                select(
                    func.count(FraudAlert.alert_id).label('total_alerts'),
                    func.count(
                        func.nullif(FraudAlert.status != 'closed', False)
                    ).label('open_alerts')
                ).where(FraudAlert.created_at >= cutoff_time)
            )
            alert_stats = alert_result.first()
            
            statistics = {
                'timeframe_hours': timeframe_hours,
                'transactions': {
                    'total': stats.total or 0,
                    'fraud_count': stats.fraud_count or 0,
                    'fraud_rate': (stats.fraud_count / stats.total * 100) if stats.total > 0 else 0,
                    'total_amount': float(stats.total_amount or 0),
                    'avg_amount': float(stats.avg_amount or 0)
                },
                'alerts': {
                    'total': alert_stats.total_alerts or 0,
                    'open': alert_stats.open_alerts or 0
                },
                'updated_at': datetime.utcnow().isoformat()
            }
            
            # Cache in Redis (would implement caching here)
            return statistics
    
    return asyncio.run(_process())
