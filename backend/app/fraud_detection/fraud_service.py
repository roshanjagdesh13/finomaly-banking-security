"""
Fraud Detection Service
Orchestrates the complete fraud detection pipeline
"""
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

# Add ml directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "ml"))

from ml.feature_engineering.transaction_features import TransactionFeatureEngineer
from app.ml.model_features import model_features

from app.models.transaction import Transaction, TransactionFeature
from app.models.fraud import FraudRule, FraudAlert, RiskAssessment, FraudRuleExecution
from app.repositories.transaction import TransactionRepository, TransactionFeatureRepository
from app.repositories.fraud import FraudRuleRepository
from app.fraud_detection.rule_engine import RuleEngine
from app.fraud_detection.risk_scorer import risk_scorer
from app.ml.inference import ml_inference_service
from app.core.config import settings


class FraudDetectionService:
    """
    Main fraud detection service
    Orchestrates feature engineering, ML prediction, rule evaluation, and risk scoring
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.transaction_repo = TransactionRepository(db)
        self.feature_repo = TransactionFeatureRepository(db)
        self.rule_repo = FraudRuleRepository(db)
        self.feature_engineer = TransactionFeatureEngineer()
    
    async def evaluate_transaction(
        self,
        transaction: Transaction
    ) -> Dict[str, Any]:
        """
        Evaluate transaction for fraud
        
        Complete fraud detection pipeline:
        1. Feature engineering
        2. ML prediction
        3. Rule evaluation
        4. Risk scoring
        5. Alert generation
        
        Args:
            transaction: Transaction to evaluate
            
        Returns:
            Evaluation results
        """
        # Step 1: Gather historical context
        context = await self._gather_context(transaction)
        
        # Step 2: Engineer features
        features = await self._engineer_features(transaction, context)
        
        # Step 3: Store features
        await self._store_features(transaction.id, features)
        
        # Step 4: Get ML predictions
        ml_predictions = self._get_ml_predictions(features)
        
        # Step 5: Evaluate rules
        rules = await self.rule_repo.get_active_rules()
        rule_results = RuleEngine.evaluate_all_rules(
            rules, transaction, features, context
        )
        
        # Step 6: Store rule executions
        await self._store_rule_executions(transaction.id, rule_results)
        
        # Step 7: Calculate risk score
        risk_assessment = risk_scorer.calculate_risk_score(
            ml_predictions=ml_predictions,
            rule_results=rule_results,
            behavioral_signals=features,
            velocity_metrics=context.get("velocity_stats", {})
        )
        
        # Step 8: Store risk assessment
        await self._store_risk_assessment(transaction.id, risk_assessment, ml_predictions)
        
        # Step 9: Update transaction risk
        await self._update_transaction_risk(transaction.id, risk_assessment)
        
        # Step 10: Generate alert if needed
        alert = None
        if risk_assessment["requires_review"]:
            alert = await self._generate_alert(transaction, risk_assessment, rule_results)
        
        await self.db.commit()
        
        return {
            "transaction_id": transaction.id,
            "risk_score": risk_assessment["overall_risk_score"],
            "risk_level": risk_assessment["risk_level"],
            "is_suspicious": risk_assessment["requires_review"],
            "alert_generated": alert is not None,
            "alert_id": alert.alert_id if alert else None,
            "triggered_rules": [r["rule_code"] for r in rule_results["triggered_rules"]],
            "ml_available": ml_predictions is not None,
            "risk_factors": risk_assessment["risk_factors"][:5]  # Top 5
        }
    
    async def _gather_context(self, transaction: Transaction) -> Dict[str, Any]:
        """Gather historical context for fraud detection"""
        context = {}
        
        if not transaction.sender_account_id:
            return context
        
        # Get account statistics
        account_stats = await self.transaction_repo.get_transaction_statistics(
            account_id=transaction.sender_account_id,
            days_back=settings.FEATURE_LOOKBACK_DAYS
        )
        context["account_stats"] = account_stats
        
        # Get velocity metrics
        velocity_stats = await self.transaction_repo.get_velocity_metrics(
            account_id=transaction.sender_account_id,
            window_minutes=settings.FEATURE_VELOCITY_WINDOW_MINUTES
        )
        context["velocity_stats"] = velocity_stats
        
        # Get account transactions for behavioral analysis
        recent_transactions = await self.transaction_repo.get_account_transactions(
            account_id=transaction.sender_account_id,
            limit=settings.FEATURE_TRANSACTION_HISTORY_LIMIT,
            days_back=settings.FEATURE_LOOKBACK_DAYS
        )
        
        # Extract historical patterns
        known_merchants = {t.merchant_id for t in recent_transactions if t.merchant_id}
        known_devices = {t.device_id for t in recent_transactions if t.device_id}
        known_countries = {t.transaction_country for t in recent_transactions if t.transaction_country}
        
        context["known_merchants"] = known_merchants
        context["known_devices"] = known_devices
        context["known_countries"] = known_countries
        context["total_transactions"] = len(recent_transactions)
        
        # Calculate account age
        if recent_transactions:
            first_transaction = min(recent_transactions, key=lambda t: t.transaction_timestamp)
            context["account_age_days"] = (datetime.utcnow() - first_transaction.transaction_timestamp).days
            
            last_transaction = max(recent_transactions, key=lambda t: t.transaction_timestamp)
            context["days_since_last_transaction"] = (datetime.utcnow() - last_transaction.transaction_timestamp).days
        
        return context
    
    async def _engineer_features(
        self,
        transaction: Transaction,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Engineer ML features from transaction and context"""
        transaction_data = {
            "transaction_timestamp": transaction.transaction_timestamp,
            "amount": transaction.amount,
            "merchant_id": transaction.merchant_id,
            "device_id": transaction.device_id,
            "transaction_country": transaction.transaction_country,
            "latitude": transaction.latitude,
            "longitude": transaction.longitude
        }
        
        features = self.feature_engineer.engineer_all_features(
            transaction_data=transaction_data,
            account_stats=context.get("account_stats", {}),
            velocity_stats=context.get("velocity_stats", {}),
            historical_data=context
        )
        
        features.update(model_features(transaction))
        return features
    
    async def _store_features(self, transaction_id: int, features: Dict[str, Any]) -> None:
        """Store computed features in database"""
        await self.feature_repo.create(
            transaction_id=transaction_id,
            hour_of_day=features.get("hour_of_day"),
            day_of_week=features.get("day_of_week"),
            is_weekend=features.get("is_weekend"),
            is_night_transaction=features.get("is_night_transaction"),
            amount_deviation_from_avg=features.get("amount_deviation_from_avg"),
            transactions_last_hour=features.get("transactions_last_hour"),
            transactions_last_day=features.get("transactions_last_day"),
            transactions_last_week=features.get("transactions_last_week"),
            amount_last_hour=features.get("amount_last_hour"),
            amount_last_day=features.get("amount_last_day"),
            is_new_merchant=features.get("is_new_merchant"),
            is_new_device=features.get("is_new_device"),
            is_new_location=features.get("is_unusual_location"),
            is_unusual_time=features.get("is_night_transaction"),
            days_since_account_opening=features.get("account_age_days"),
            days_since_last_transaction=features.get("days_since_last_transaction"),
            total_transaction_count=features.get("total_transactions"),
            additional_features=features,
            feature_version="1.0",
            computed_at=datetime.utcnow()
        )
        await self.db.flush()
    
    def _get_ml_predictions(self, features: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get ML model predictions"""
        if not ml_inference_service.is_available():
            return None
        
        predictions = {}
        
        # Fraud classifier prediction
        fraud_pred = ml_inference_service.predict_fraud(features)
        if fraud_pred:
            predictions["fraud_classifier"] = fraud_pred
        
        # Anomaly detection
        anomaly_pred = ml_inference_service.detect_anomaly(features)
        if anomaly_pred:
            predictions["anomaly_detector"] = anomaly_pred
        
        return predictions if predictions else None
    
    async def _store_rule_executions(
        self,
        transaction_id: int,
        rule_results: Dict[str, Any]
    ) -> None:
        """Store rule execution records"""
        # This would store FraudRuleExecution records
        # Simplified for now
        pass
    
    async def _store_risk_assessment(
        self,
        transaction_id: int,
        risk_assessment: Dict[str, Any],
        ml_predictions: Optional[Dict[str, Any]]
    ) -> None:
        """Store comprehensive risk assessment"""
        # Extract ML scores if available
        ml_fraud_prob = None
        ml_anomaly_score = None
        
        if ml_predictions:
            ml_fraud_prob = ml_predictions.get("fraud_classifier", {}).get("fraud_probability")
            ml_anomaly_score = ml_predictions.get("anomaly_detector", {}).get("anomaly_score")
        
        # Create risk assessment record
        from app.repositories.fraud import RiskAssessmentRepository
        risk_repo = RiskAssessmentRepository(self.db)
        
        await risk_repo.create(
            transaction_id=transaction_id,
            overall_risk_score=risk_assessment["overall_risk_score"],
            risk_level=risk_assessment["risk_level"],
            ml_fraud_probability=ml_fraud_prob,
            ml_anomaly_score=ml_anomaly_score,
            rule_based_score=risk_assessment["component_scores"]["rule_score"],
            behavioral_score=risk_assessment["component_scores"]["behavioral_score"],
            velocity_score=risk_assessment["component_scores"]["velocity_score"],
            score_components=risk_assessment["component_scores"],
            scoring_weights=risk_assessment["scoring_weights"],
            risk_factors=risk_assessment["risk_factors"],
            assessment_timestamp=datetime.utcnow(),
            assessment_version="1.0"
        )
        await self.db.flush()
    
    async def _update_transaction_risk(
        self,
        transaction_id: int,
        risk_assessment: Dict[str, Any]
    ) -> None:
        """Update transaction with risk information"""
        await self.transaction_repo.update(
            transaction_id,
            risk_score=risk_assessment["overall_risk_score"],
            risk_level=risk_assessment["risk_level"],
            is_suspicious=risk_assessment["requires_review"],
            fraud_checked=True,
            fraud_checked_at=datetime.utcnow()
        )
        await self.db.flush()
    
    async def _generate_alert(
        self,
        transaction: Transaction,
        risk_assessment: Dict[str, Any],
        rule_results: Dict[str, Any]
    ) -> Optional[FraudAlert]:
        """Generate fraud alert for suspicious transaction"""
        from app.repositories.fraud import FraudAlertRepository
        alert_repo = FraudAlertRepository(self.db)
        
        # Generate alert ID
        alert_id = f"ALERT{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{transaction.id}"
        
        # Determine severity
        risk_score = risk_assessment["overall_risk_score"]
        if risk_score >= 85:
            severity = "critical"
            priority = 5
        elif risk_score >= 75:
            severity = "high"
            priority = 4
        elif risk_score >= 50:
            severity = "medium"
            priority = 3
        else:
            severity = "low"
            priority = 2
        
        # Build detection reasons
        detection_reasons = [
            factor["description"]
            for factor in risk_assessment["risk_factors"][:5]
        ]
        
        # Create alert
        alert = await alert_repo.create(
            alert_id=alert_id,
            transaction_id=transaction.id,
            alert_type="hybrid",  # Combined ML + Rules
            severity=severity,
            risk_score=risk_score,
            title=f"Suspicious Transaction: ${transaction.amount}",
            description=f"Transaction flagged with risk score {risk_score}",
            detection_reasons=detection_reasons,
            triggered_rules=[r["rule_code"] for r in rule_results["triggered_rules"]],
            status="new",
            priority=priority,
            escalated=risk_assessment.get("requires_escalation", False),
            alert_timestamp=datetime.utcnow()
        )
        
        await self.db.flush()
        return alert
