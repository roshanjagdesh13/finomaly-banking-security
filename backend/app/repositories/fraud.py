"""
Fraud Detection Repositories
Database operations for fraud rules, alerts, and risk assessments
"""
from typing import Any, Dict, List, Optional
from sqlalchemy import select, and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fraud import FraudRule, FraudAlert, RiskAssessment, FraudRuleExecution
from app.repositories.base import BaseRepository


class FraudRuleRepository(BaseRepository[FraudRule]):
    """Repository for fraud rules"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(FraudRule, db)
    
    async def get_by_rule_code(self, rule_code: str) -> Optional[FraudRule]:
        """Get rule by code"""
        return await self.get_by(rule_code=rule_code)
    
    async def get_active_rules(self) -> List[FraudRule]:
        """Get all active rules"""
        result = await self.db.execute(
            select(FraudRule)
            .where(FraudRule.is_enabled == True)
            .order_by(FraudRule.severity.desc(), FraudRule.risk_weight.desc())
        )
        return list(result.scalars().all())
    
    async def increment_execution_count(self, rule_id: int) -> None:
        """Increment rule execution counter"""
        rule = await self.get(rule_id)
        if rule:
            rule.execution_count += 1
            await self.db.flush()
    
    async def increment_trigger_count(self, rule_id: int) -> None:
        """Increment rule trigger counter"""
        rule = await self.get(rule_id)
        if rule:
            rule.trigger_count += 1
            await self.db.flush()


class FraudAlertRepository(BaseRepository[FraudAlert]):
    """Repository for fraud alerts"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(FraudAlert, db)
    
    async def get_by_alert_id(self, alert_id: str) -> Optional[FraudAlert]:
        """Get alert by alert ID"""
        return await self.get_by(alert_id=alert_id)
    
    async def get_by_transaction(self, transaction_id: int) -> List[FraudAlert]:
        """Get alerts for a transaction"""
        result = await self.db.execute(
            select(FraudAlert)
            .where(FraudAlert.transaction_id == transaction_id)
            .order_by(desc(FraudAlert.alert_timestamp))
        )
        return list(result.scalars().all())
    
    async def get_unresolved_alerts(self, limit: int = 100) -> List[FraudAlert]:
        """Get unresolved alerts"""
        result = await self.db.execute(
            select(FraudAlert)
            .where(FraudAlert.status.in_(['new', 'under_investigation', 'escalated']))
            .order_by(desc(FraudAlert.priority), desc(FraudAlert.alert_timestamp))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_alerts_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> tuple[List[FraudAlert], int]:
        """Get paginated alerts with filtering"""
        from sqlalchemy import func
        from typing import Dict, Any
        
        query = select(FraudAlert)
        count_query = select(func.count()).select_from(FraudAlert)
        
        # Apply filters
        if filters:
            conditions = []
            
            if filters.get("status"):
                conditions.append(FraudAlert.status == filters["status"])
            
            if filters.get("severity"):
                conditions.append(FraudAlert.severity == filters["severity"])
            
            if filters.get("assigned_to"):
                conditions.append(FraudAlert.assigned_to == filters["assigned_to"])
            
            if filters.get("priority"):
                conditions.append(FraudAlert.priority == filters["priority"])
            
            if conditions:
                query = query.where(and_(*conditions))
                count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()
        
        # Apply sorting
        query = query.order_by(desc(FraudAlert.priority), desc(FraudAlert.alert_timestamp))
        
        # Apply pagination
        skip = (page - 1) * page_size
        query = query.offset(skip).limit(page_size)
        
        # Execute query
        result = await self.db.execute(query)
        alerts = list(result.scalars().all())
        
        return alerts, total
    
    async def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert statistics"""
        # Total alerts
        total_result = await self.db.execute(
            select(func.count()).select_from(FraudAlert)
        )
        total = total_result.scalar_one()
        
        # By status
        status_result = await self.db.execute(
            select(FraudAlert.status, func.count())
            .group_by(FraudAlert.status)
        )
        by_status = {row[0]: row[1] for row in status_result.all()}
        
        # By severity
        severity_result = await self.db.execute(
            select(FraudAlert.severity, func.count())
            .group_by(FraudAlert.severity)
        )
        by_severity = {row[0]: row[1] for row in severity_result.all()}
        
        return {
            "total": total,
            "by_status": by_status,
            "by_severity": by_severity
        }


class RiskAssessmentRepository(BaseRepository[RiskAssessment]):
    """Repository for risk assessments"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(RiskAssessment, db)
    
    async def get_by_transaction(self, transaction_id: int) -> Optional[RiskAssessment]:
        """Get risk assessment for a transaction"""
        result = await self.db.execute(
            select(RiskAssessment)
            .where(RiskAssessment.transaction_id == transaction_id)
            .order_by(desc(RiskAssessment.assessment_timestamp))
        )
        return result.scalars().first()


class FraudRuleExecutionRepository(BaseRepository[FraudRuleExecution]):
    """Repository for rule execution records"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(FraudRuleExecution, db)
    
    async def get_executions_for_transaction(
        self,
        transaction_id: int
    ) -> List[FraudRuleExecution]:
        """Get all rule executions for a transaction"""
        result = await self.db.execute(
            select(FraudRuleExecution)
            .where(FraudRuleExecution.transaction_id == transaction_id)
        )
        return list(result.scalars().all())
