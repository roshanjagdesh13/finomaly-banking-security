"""
Risk Scoring Engine
Combines multiple fraud signals into a unified risk score
"""
from typing import Dict, Any, List, Optional
from decimal import Decimal

from app.core.config import settings


class RiskScorer:
    """
    Dynamic risk scoring engine
    Combines ML predictions, rules, behavioral signals, and velocity into unified score
    """
    
    def __init__(self):
        # Load weights from config
        self.ml_weight = settings.RISK_WEIGHT_ML_MODEL
        self.rules_weight = settings.RISK_WEIGHT_RULES
        self.behavior_weight = settings.RISK_WEIGHT_BEHAVIOR
        self.velocity_weight = settings.RISK_WEIGHT_VELOCITY
        
        # Risk thresholds
        self.threshold_low = settings.RISK_THRESHOLD_LOW
        self.threshold_moderate = settings.RISK_THRESHOLD_MODERATE
        self.threshold_high = settings.RISK_THRESHOLD_HIGH
        self.threshold_critical = settings.RISK_THRESHOLD_CRITICAL
    
    def calculate_risk_score(
        self,
        ml_predictions: Optional[Dict[str, Any]],
        rule_results: Dict[str, Any],
        behavioral_signals: Dict[str, Any],
        velocity_metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive risk score
        
        Args:
            ml_predictions: ML model predictions
            rule_results: Rule engine results
            behavioral_signals: Behavioral analysis results
            velocity_metrics: Transaction velocity metrics
            
        Returns:
            Dictionary containing risk score, level, and breakdown
        """
        # Calculate component scores (0-100 scale)
        ml_score = self._calculate_ml_score(ml_predictions)
        rule_score = self._calculate_rule_score(rule_results)
        behavioral_score = self._calculate_behavioral_score(behavioral_signals)
        velocity_score = self._calculate_velocity_score(velocity_metrics)
        
        # Calculate weighted overall score
        overall_score = (
            ml_score * self.ml_weight +
            rule_score * self.rules_weight +
            behavioral_score * self.behavior_weight +
            velocity_score * self.velocity_weight
        )
        
        # Ensure score is in valid range
        overall_score = max(0, min(100, int(overall_score)))
        
        # Determine risk level
        risk_level = self._determine_risk_level(overall_score)
        
        # Identify primary risk factors
        risk_factors = self._identify_risk_factors(
            ml_predictions,
            rule_results,
            behavioral_signals,
            velocity_metrics
        )
        
        return {
            "overall_risk_score": overall_score,
            "risk_level": risk_level,
            "component_scores": {
                "ml_score": int(ml_score),
                "rule_score": int(rule_score),
                "behavioral_score": int(behavioral_score),
                "velocity_score": int(velocity_score)
            },
            "scoring_weights": {
                "ml_weight": self.ml_weight,
                "rules_weight": self.rules_weight,
                "behavior_weight": self.behavior_weight,
                "velocity_weight": self.velocity_weight
            },
            "risk_factors": risk_factors,
            "is_high_risk": overall_score >= self.threshold_high,
            "requires_review": overall_score >= settings.AUTO_ALERT_THRESHOLD,
            "requires_escalation": overall_score >= settings.AUTO_ESCALATE_THRESHOLD
        }
    
    def _calculate_ml_score(self, ml_predictions: Optional[Dict[str, Any]]) -> float:
        """Calculate ML component score"""
        if not ml_predictions:
            return 0.0
        
        # Get fraud probability from classifier
        fraud_prob = ml_predictions.get("fraud_classifier", {}).get("fraud_probability", 0)
        classifier_score = fraud_prob * 100
        
        # Get anomaly score from detector
        anomaly_score = ml_predictions.get("anomaly_detector", {}).get("anomaly_score", 0)
        anomaly_score = anomaly_score * 100
        
        # Combine (take maximum for conservative approach)
        ml_score = max(classifier_score, anomaly_score)
        
        return ml_score
    
    def _calculate_rule_score(self, rule_results: Dict[str, Any]) -> float:
        """Calculate rule-based component score"""
        return min(rule_results.get("rule_score", 0), 100)
    
    def _calculate_behavioral_score(self, behavioral_signals: Dict[str, Any]) -> float:
        """Calculate behavioral component score"""
        score = 0.0
        
        # Check for behavioral anomalies
        if behavioral_signals.get("is_new_merchant"):
            score += 15
        
        if behavioral_signals.get("is_new_device"):
            score += 20
        
        if behavioral_signals.get("is_unusual_location"):
            score += 25
        
        if behavioral_signals.get("is_night_transaction"):
            score += 10
        
        # Amount deviation
        deviation = abs(behavioral_signals.get("amount_deviation_from_avg", 0))
        if deviation > 200:  # More than 200% deviation
            score += 30
        elif deviation > 100:  # More than 100% deviation
            score += 15
        
        return min(score, 100)
    
    def _calculate_velocity_score(self, velocity_metrics: Dict[str, Any]) -> float:
        """Calculate velocity component score"""
        score = 0.0
        
        # Check transaction frequency
        txn_last_hour = velocity_metrics.get("transactions_last_hour", 0)
        if txn_last_hour >= 10:
            score += 40
        elif txn_last_hour >= 5:
            score += 25
        elif txn_last_hour >= 3:
            score += 10
        
        # Check amount velocity
        amount_last_hour = velocity_metrics.get("amount_last_hour", 0)
        if amount_last_hour > 100000:  # More than $100k in an hour
            score += 35
        elif amount_last_hour > 50000:
            score += 20
        elif amount_last_hour > 25000:
            score += 10
        
        # Check rapid succession
        if velocity_metrics.get("velocity_ratio_hour_to_day", 0) > 0.5:
            score += 15
        
        return min(score, 100)
    
    def _determine_risk_level(self, score: int) -> str:
        """Determine risk level from score"""
        if score >= self.threshold_critical:
            return "critical"
        elif score >= self.threshold_high:
            return "high"
        elif score >= self.threshold_moderate:
            return "moderate"
        else:
            return "low"
    
    def _identify_risk_factors(
        self,
        ml_predictions: Optional[Dict[str, Any]],
        rule_results: Dict[str, Any],
        behavioral_signals: Dict[str, Any],
        velocity_metrics: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Identify and rank primary risk factors"""
        risk_factors = []
        
        # ML-based factors
        if ml_predictions:
            fraud_prob = ml_predictions.get("fraud_classifier", {}).get("fraud_probability", 0)
            if fraud_prob > 0.7:
                risk_factors.append({
                    "factor": "high_fraud_probability",
                    "description": f"ML model predicts {fraud_prob*100:.1f}% fraud probability",
                    "severity": "high" if fraud_prob > 0.85 else "medium",
                    "contribution": int(fraud_prob * 40)
                })
            
            anomaly_score = ml_predictions.get("anomaly_detector", {}).get("anomaly_score", 0)
            if anomaly_score > 0.7:
                risk_factors.append({
                    "factor": "behavioral_anomaly",
                    "description": "Transaction significantly deviates from normal patterns",
                    "severity": "high" if anomaly_score > 0.85 else "medium",
                    "contribution": int(anomaly_score * 30)
                })
        
        # Rule-based factors
        triggered_rules = rule_results.get("triggered_rules", [])
        for rule in triggered_rules:
            risk_factors.append({
                "factor": "rule_violation",
                "description": f"Triggered rule: {rule['rule_name']}",
                "severity": rule["severity"],
                "contribution": int(rule["risk_weight"] * 10),
                "rule_code": rule["rule_code"]
            })
        
        # Behavioral factors
        if behavioral_signals.get("is_new_device"):
            risk_factors.append({
                "factor": "new_device",
                "description": "Transaction from previously unseen device",
                "severity": "medium",
                "contribution": 20
            })
        
        if behavioral_signals.get("is_unusual_location"):
            risk_factors.append({
                "factor": "unusual_location",
                "description": "Transaction from unusual geographic location",
                "severity": "medium",
                "contribution": 25
            })
        
        # Velocity factors
        txn_last_hour = velocity_metrics.get("transactions_last_hour", 0)
        if txn_last_hour >= 5:
            risk_factors.append({
                "factor": "high_velocity",
                "description": f"{txn_last_hour} transactions in the last hour",
                "severity": "high" if txn_last_hour >= 10 else "medium",
                "contribution": min(txn_last_hour * 4, 40)
            })
        
        # Sort by contribution (descending)
        risk_factors.sort(key=lambda x: x.get("contribution", 0), reverse=True)
        
        return risk_factors[:10]  # Return top 10 factors


# Global risk scorer instance
risk_scorer = RiskScorer()
