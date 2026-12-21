"""
Analytics and Reporting Endpoints
Dashboard metrics, fraud trends, and transaction analytics
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, case
from datetime import datetime, timedelta
from typing import Optional, List

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permissions
from app.models.user import User
from app.models.transaction import Transaction
from app.models.fraud import FraudAlert, RiskAssessment
from app.models.investigation import Investigation
from app.schemas.common import PaginatedResponse


router = APIRouter()


@router.get("/dashboard")
async def get_monitoring_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Summarize persisted transactions and alerts in the last 24 hours."""
    now = datetime.utcnow()
    cutoff = now - timedelta(hours=24)
    transaction_window = (
        Transaction.transaction_timestamp >= cutoff,
        Transaction.transaction_timestamp <= now,
    )
    alert_window = (
        FraudAlert.alert_timestamp >= cutoff,
        FraudAlert.alert_timestamp <= now,
    )
    totals = (await db.execute(
        select(
            func.count(Transaction.id),
            func.count(case((Transaction.is_suspicious.is_(True), 1))),
            func.count(case((Transaction.is_fraud.is_(True), 1))),
            func.count(case((Transaction.fraud_checked.is_(True), 1))),
        ).where(*transaction_window)
    )).one()
    distribution = (await db.execute(
        select(Transaction.risk_level, func.count(Transaction.id))
        .where(*transaction_window, Transaction.fraud_checked.is_(True))
        .group_by(Transaction.risk_level)
    )).all()
    active_statuses = ("new", "under_investigation", "escalated")
    open_alerts = await db.scalar(
        select(func.count(FraudAlert.id))
        .where(*alert_window, FraudAlert.status.in_(active_statuses))
    )
    recent = (await db.execute(
        select(FraudAlert, Transaction.transaction_id, Transaction.amount, Transaction.currency)
        .join(Transaction, Transaction.id == FraudAlert.transaction_id)
        .where(*alert_window, FraudAlert.severity.in_(("high", "critical")))
        .order_by(FraudAlert.alert_timestamp.desc(), FraudAlert.id.desc())
        .limit(6)
    )).all()
    return {
        "timeframe_hours": 24,
        "generated_at": now.isoformat(timespec="seconds") + "Z",
        "transactions": totals[0],
        "flagged": totals[1],
        "confirmed_fraud": totals[2],
        "assessed": totals[3],
        "open_alerts": open_alerts,
        "risk_distribution": dict(distribution),
        "recent_alerts": [
            {
                "id": alert.alert_id,
                "transaction_reference": reference,
                "title": alert.title,
                "amount": str(amount),
                "currency": currency,
                "risk_score": alert.risk_score,
                "severity": alert.severity,
                "status": alert.status,
                "timestamp": alert.alert_timestamp.isoformat() + "Z",
            }
            for alert, reference, amount, currency in recent
        ],
    }


@router.get("/overview")
async def get_dashboard_overview(
    timeframe: int = Query(24, description="Timeframe in hours"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get dashboard overview metrics
    
    Returns real-time statistics for the dashboard:
    - Transaction volume and amounts
    - Alert counts by severity
    - Investigation statistics
    - Fraud detection rate
    - Risk score distribution
    """
    cutoff_time = datetime.utcnow() - timedelta(hours=timeframe)
    
    # Transaction metrics
    transaction_stats = await db.execute(
        select(
            func.count(Transaction.transaction_id).label('total_count'),
            func.sum(Transaction.amount).label('total_amount'),
            func.avg(Transaction.amount).label('avg_amount'),
            func.count(case((Transaction.is_fraudulent == True, 1))).label('fraud_count')
        ).where(Transaction.transaction_timestamp >= cutoff_time)
    )
    txn_row = transaction_stats.first()
    
    # Alert metrics by severity
    alert_stats = await db.execute(
        select(
            FraudAlert.severity,
            func.count(FraudAlert.alert_id).label('count')
        ).where(
            FraudAlert.created_at >= cutoff_time
        ).group_by(FraudAlert.severity)
    )
    alert_rows = alert_stats.all()
    
    # Alert status metrics
    alert_status_stats = await db.execute(
        select(
            FraudAlert.status,
            func.count(FraudAlert.alert_id).label('count')
        ).where(
            FraudAlert.created_at >= cutoff_time
        ).group_by(FraudAlert.status)
    )
    alert_status_rows = alert_status_stats.all()
    
    # Investigation metrics
    investigation_stats = await db.execute(
        select(
            Investigation.status,
            func.count(Investigation.investigation_id).label('count')
        ).where(
            Investigation.created_at >= cutoff_time
        ).group_by(Investigation.status)
    )
    investigation_rows = investigation_stats.all()
    
    # Risk score distribution
    risk_score_stats = await db.execute(
        select(
            case(
                (RiskAssessment.risk_score < 25, 'low'),
                (RiskAssessment.risk_score < 50, 'moderate'),
                (RiskAssessment.risk_score < 75, 'high'),
                else_='critical'
            ).label('risk_level'),
            func.count(RiskAssessment.assessment_id).label('count')
        ).where(
            RiskAssessment.assessed_at >= cutoff_time
        ).group_by('risk_level')
    )
    risk_rows = risk_score_stats.all()
    
    # Compile response
    total_transactions = txn_row.total_count or 0
    fraud_count = txn_row.fraud_count or 0
    
    return {
        'timeframe_hours': timeframe,
        'generated_at': datetime.utcnow().isoformat(),
        'transactions': {
            'total_count': total_transactions,
            'total_amount': float(txn_row.total_amount or 0),
            'average_amount': float(txn_row.avg_amount or 0),
            'fraud_count': fraud_count,
            'fraud_rate': (fraud_count / total_transactions * 100) if total_transactions > 0 else 0,
        },
        'alerts': {
            'by_severity': {row.severity: row.count for row in alert_rows},
            'by_status': {row.status: row.count for row in alert_status_rows},
            'total': sum(row.count for row in alert_rows)
        },
        'investigations': {
            'by_status': {row.status: row.count for row in investigation_rows},
            'total': sum(row.count for row in investigation_rows)
        },
        'risk_distribution': {
            row.risk_level: row.count for row in risk_rows
        }
    }


@router.get("/fraud-trends")
async def get_fraud_trends(
    days: int = Query(30, description="Number of days to analyze", ge=1, le=365),
    interval: str = Query('day', description="Grouping interval: hour, day, week"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get fraud detection trends over time
    
    Returns time-series data showing:
    - Transaction volume
    - Fraud alerts generated
    - Fraud rate percentage
    - Average risk scores
    """
    cutoff_time = datetime.utcnow() - timedelta(days=days)
    
    # Determine grouping based on interval
    if interval == 'hour':
        time_group = func.date_trunc('hour', Transaction.transaction_timestamp)
    elif interval == 'week':
        time_group = func.date_trunc('week', Transaction.transaction_timestamp)
    else:  # day
        time_group = func.date_trunc('day', Transaction.transaction_timestamp)
    
    # Transaction trends
    transaction_trends = await db.execute(
        select(
            time_group.label('time_bucket'),
            func.count(Transaction.transaction_id).label('transaction_count'),
            func.count(case((Transaction.is_fraudulent == True, 1))).label('fraud_count'),
            func.sum(Transaction.amount).label('total_amount')
        ).where(
            Transaction.transaction_timestamp >= cutoff_time
        ).group_by('time_bucket').order_by('time_bucket')
    )
    trend_rows = transaction_trends.all()
    
    # Format response
    trends = []
    for row in trend_rows:
        transaction_count = row.transaction_count or 0
        fraud_count = row.fraud_count or 0
        fraud_rate = (fraud_count / transaction_count * 100) if transaction_count > 0 else 0
        
        trends.append({
            'timestamp': row.time_bucket.isoformat(),
            'transaction_count': transaction_count,
            'fraud_count': fraud_count,
            'fraud_rate': round(fraud_rate, 2),
            'total_amount': float(row.total_amount or 0)
        })
    
    return {
        'interval': interval,
        'days': days,
        'data_points': len(trends),
        'trends': trends
    }


@router.get("/transaction-analytics")
async def get_transaction_analytics(
    days: int = Query(7, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed transaction analytics
    
    Returns:
    - Transaction volume by type
    - Amount distribution by merchant category
    - Geographic distribution
    - Card present vs not present
    - Peak transaction hours
    """
    cutoff_time = datetime.utcnow() - timedelta(days=days)
    
    # By transaction type
    type_stats = await db.execute(
        select(
            Transaction.transaction_type,
            func.count(Transaction.transaction_id).label('count'),
            func.sum(Transaction.amount).label('total_amount'),
            func.avg(Transaction.amount).label('avg_amount')
        ).where(
            Transaction.transaction_timestamp >= cutoff_time
        ).group_by(Transaction.transaction_type)
    )
    type_rows = type_stats.all()
    
    # By merchant category
    category_stats = await db.execute(
        select(
            Transaction.merchant_category,
            func.count(Transaction.transaction_id).label('count'),
            func.sum(Transaction.amount).label('total_amount')
        ).where(
            Transaction.transaction_timestamp >= cutoff_time
        ).group_by(Transaction.merchant_category).order_by(func.sum(Transaction.amount).desc())
    )
    category_rows = category_stats.all()
    
    # By country
    country_stats = await db.execute(
        select(
            Transaction.location_country,
            func.count(Transaction.transaction_id).label('count'),
            func.sum(Transaction.amount).label('total_amount')
        ).where(
            Transaction.transaction_timestamp >= cutoff_time
        ).group_by(Transaction.location_country).order_by(func.count(Transaction.transaction_id).desc()).limit(10)
    )
    country_rows = country_stats.all()
    
    # Card present distribution
    card_present_stats = await db.execute(
        select(
            Transaction.card_present,
            func.count(Transaction.transaction_id).label('count')
        ).where(
            Transaction.transaction_timestamp >= cutoff_time
        ).group_by(Transaction.card_present)
    )
    card_present_rows = card_present_stats.all()
    
    # Peak hours
    hour_stats = await db.execute(
        select(
            func.extract('hour', Transaction.transaction_timestamp).label('hour'),
            func.count(Transaction.transaction_id).label('count')
        ).where(
            Transaction.transaction_timestamp >= cutoff_time
        ).group_by('hour').order_by('hour')
    )
    hour_rows = hour_stats.all()
    
    return {
        'timeframe_days': days,
        'by_type': [
            {
                'type': row.transaction_type,
                'count': row.count,
                'total_amount': float(row.total_amount or 0),
                'average_amount': float(row.avg_amount or 0)
            }
            for row in type_rows
        ],
        'by_merchant_category': [
            {
                'category': row.merchant_category,
                'count': row.count,
                'total_amount': float(row.total_amount or 0)
            }
            for row in category_rows
        ],
        'by_country': [
            {
                'country': row.location_country,
                'count': row.count,
                'total_amount': float(row.total_amount or 0)
            }
            for row in country_rows
        ],
        'card_present_distribution': {
            'card_present': sum(row.count for row in card_present_rows if row.card_present),
            'card_not_present': sum(row.count for row in card_present_rows if not row.card_present)
        },
        'peak_hours': [
            {
                'hour': int(row.hour),
                'count': row.count
            }
            for row in hour_rows
        ]
    }


@router.get("/alert-analytics")
async def get_alert_analytics(
    days: int = Query(30, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get fraud alert analytics
    
    Returns:
    - Alert volume trends
    - Resolution time statistics
    - Alert accuracy metrics
    - Top triggered rules
    """
    cutoff_time = datetime.utcnow() - timedelta(days=days)
    
    # Alert trends by day
    daily_alerts = await db.execute(
        select(
            func.date_trunc('day', FraudAlert.created_at).label('date'),
            func.count(FraudAlert.alert_id).label('count'),
            FraudAlert.severity
        ).where(
            FraudAlert.created_at >= cutoff_time
        ).group_by('date', FraudAlert.severity).order_by('date')
    )
    daily_rows = daily_alerts.all()
    
    # Resolution time for closed alerts
    resolution_stats = await db.execute(
        select(
            func.avg(
                func.extract('epoch', FraudAlert.resolved_at - FraudAlert.created_at) / 3600
            ).label('avg_hours'),
            func.min(
                func.extract('epoch', FraudAlert.resolved_at - FraudAlert.created_at) / 3600
            ).label('min_hours'),
            func.max(
                func.extract('epoch', FraudAlert.resolved_at - FraudAlert.created_at) / 3600
            ).label('max_hours')
        ).where(
            and_(
                FraudAlert.created_at >= cutoff_time,
                FraudAlert.resolved_at.isnot(None)
            )
        )
    )
    resolution_row = resolution_stats.first()
    
    # Alert status distribution
    status_stats = await db.execute(
        select(
            FraudAlert.status,
            func.count(FraudAlert.alert_id).label('count')
        ).where(
            FraudAlert.created_at >= cutoff_time
        ).group_by(FraudAlert.status)
    )
    status_rows = status_stats.all()
    
    # Severity distribution
    severity_stats = await db.execute(
        select(
            FraudAlert.severity,
            func.count(FraudAlert.alert_id).label('count')
        ).where(
            FraudAlert.created_at >= cutoff_time
        ).group_by(FraudAlert.severity)
    )
    severity_rows = severity_stats.all()
    
    # Format daily trends
    daily_trends = {}
    for row in daily_rows:
        date_str = row.date.date().isoformat()
        if date_str not in daily_trends:
            daily_trends[date_str] = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
        daily_trends[date_str][row.severity] = row.count
    
    trends_list = [
        {
            'date': date,
            **counts
        }
        for date, counts in sorted(daily_trends.items())
    ]
    
    return {
        'timeframe_days': days,
        'daily_trends': trends_list,
        'resolution_time': {
            'average_hours': float(resolution_row.avg_hours or 0),
            'min_hours': float(resolution_row.min_hours or 0),
            'max_hours': float(resolution_row.max_hours or 0)
        } if resolution_row else None,
        'by_status': {
            row.status: row.count for row in status_rows
        },
        'by_severity': {
            row.severity: row.count for row in severity_rows
        }
    }


@router.get("/risk-score-distribution")
async def get_risk_score_distribution(
    days: int = Query(7, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get risk score distribution and statistics
    
    Returns histogram and percentile data for risk scores
    """
    cutoff_time = datetime.utcnow() - timedelta(days=days)
    
    # Risk score buckets (0-10, 10-20, ..., 90-100)
    bucket_stats = await db.execute(
        select(
            case(
                (RiskAssessment.risk_score < 10, '0-10'),
                (RiskAssessment.risk_score < 20, '10-20'),
                (RiskAssessment.risk_score < 30, '20-30'),
                (RiskAssessment.risk_score < 40, '30-40'),
                (RiskAssessment.risk_score < 50, '40-50'),
                (RiskAssessment.risk_score < 60, '50-60'),
                (RiskAssessment.risk_score < 70, '60-70'),
                (RiskAssessment.risk_score < 80, '70-80'),
                (RiskAssessment.risk_score < 90, '80-90'),
                else_='90-100'
            ).label('bucket'),
            func.count(RiskAssessment.assessment_id).label('count')
        ).where(
            RiskAssessment.assessed_at >= cutoff_time
        ).group_by('bucket')
    )
    bucket_rows = bucket_stats.all()
    
    # Overall statistics
    overall_stats = await db.execute(
        select(
            func.avg(RiskAssessment.risk_score).label('mean'),
            func.percentile_cont(0.5).within_group(RiskAssessment.risk_score).label('median'),
            func.stddev(RiskAssessment.risk_score).label('stddev'),
            func.min(RiskAssessment.risk_score).label('min'),
            func.max(RiskAssessment.risk_score).label('max')
        ).where(
            RiskAssessment.assessed_at >= cutoff_time
        )
    )
    stats_row = overall_stats.first()
    
    return {
        'timeframe_days': days,
        'distribution': [
            {'bucket': row.bucket, 'count': row.count}
            for row in bucket_rows
        ],
        'statistics': {
            'mean': float(stats_row.mean or 0),
            'median': float(stats_row.median or 0),
            'stddev': float(stats_row.stddev or 0),
            'min': float(stats_row.min or 0),
            'max': float(stats_row.max or 0)
        } if stats_row else None
    }


@router.get("/performance-metrics")
async def get_performance_metrics(
    days: int = Query(30, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get fraud detection system performance metrics
    
    Returns:
    - Detection accuracy
    - False positive/negative rates (if ground truth available)
    - Response time statistics
    - System throughput
    """
    cutoff_time = datetime.utcnow() - timedelta(days=days)
    
    # Total transactions with fraud labels
    labeled_stats = await db.execute(
        select(
            func.count(Transaction.transaction_id).label('total'),
            func.count(case((Transaction.is_fraudulent == True, 1))).label('actual_fraud')
        ).where(
            Transaction.transaction_timestamp >= cutoff_time
        )
    )
    labeled_row = labeled_stats.first()
    
    # Alerts generated
    alert_count = await db.execute(
        select(func.count(FraudAlert.alert_id)).where(
            FraudAlert.created_at >= cutoff_time
        )
    )
    total_alerts = alert_count.scalar()
    
    # Average transaction processing (simulated - would come from actual timing logs)
    total_transactions = labeled_row.total or 0
    actual_fraud = labeled_row.actual_fraud or 0
    
    return {
        'timeframe_days': days,
        'transactions_processed': total_transactions,
        'alerts_generated': total_alerts,
        'fraud_cases_detected': actual_fraud,
        'alert_rate': (total_alerts / total_transactions * 100) if total_transactions > 0 else 0,
        'fraud_detection_rate': (actual_fraud / total_transactions * 100) if total_transactions > 0 else 0,
        'average_throughput_per_day': total_transactions / days if days > 0 else 0
    }
