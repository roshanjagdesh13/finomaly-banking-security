"""
Rule-Based Fraud Detection Engine
Evaluates transactions against configurable fraud detection rules
"""
from typing import List, Dict, Any, Tuple
from decimal import Decimal
from datetime import datetime
import operator

from app.models.fraud import FraudRule
from app.models.transaction import Transaction


class RuleEngine:
    """
    Rule-based fraud detection engine
    Evaluates transactions against configured rules
    """
    
    # Operator mapping for rule evaluation
    OPERATORS = {
        "equals": operator.eq,
        "not_equals": operator.ne,
        "greater_than": operator.gt,
        "greater_than_or_equal": operator.ge,
        "less_than": operator.lt,
        "less_than_or_equal": operator.le,
        "contains": lambda a, b: b in a,
        "not_contains": lambda a, b: b not in a,
        "in": lambda a, b: a in b,
        "not_in": lambda a, b: a not in b,
    }
    
    @classmethod
    def evaluate_rule(
        cls,
        rule: FraudRule,
        transaction: Transaction,
        features: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Evaluate a single rule against a transaction
        
        Args:
            rule: Fraud rule to evaluate
            transaction: Transaction to check
            features: Computed transaction features
            context: Additional context (velocity, history, etc.)
            
        Returns:
            Tuple of (triggered, evidence)
        """
        if not rule.is_enabled:
            return False, {}
        
        rule_type = rule.rule_type
        parameters = rule.parameters
        
        try:
            if rule_type == "threshold":
                return cls._evaluate_threshold_rule(
                    parameters, transaction, features
                )
            elif rule_type == "velocity":
                return cls._evaluate_velocity_rule(
                    parameters, context.get("velocity_stats", {})
                )
            elif rule_type == "behavioral":
                return cls._evaluate_behavioral_rule(
                    parameters, features
                )
            elif rule_type == "geographic":
                return cls._evaluate_geographic_rule(
                    parameters, transaction, context
                )
            elif rule_type == "merchant":
                return cls._evaluate_merchant_rule(
                    parameters, transaction, context
                )
            elif rule_type == "device":
                return cls._evaluate_device_rule(
                    parameters, transaction, context
                )
            elif rule_type == "pattern":
                return cls._evaluate_pattern_rule(
                    parameters, transaction, context
                )
            else:
                return False, {"error": f"Unknown rule type: {rule_type}"}
                
        except Exception as e:
            return False, {"error": f"Rule evaluation error: {str(e)}"}
    
    @classmethod
    def _evaluate_threshold_rule(
        cls,
        parameters: Dict[str, Any],
        transaction: Transaction,
        features: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate threshold-based rule"""
        field = parameters.get("field")
        operator_name = parameters.get("operator", "greater_than")
        threshold_value = parameters.get("value")
        
        # Get field value
        if hasattr(transaction, field):
            actual_value = getattr(transaction, field)
        elif field in features:
            actual_value = features[field]
        else:
            return False, {"error": f"Field not found: {field}"}
        
        # Convert types if needed
        if isinstance(threshold_value, (int, float)) and isinstance(actual_value, Decimal):
            actual_value = float(actual_value)
        
        # Evaluate condition
        op_func = cls.OPERATORS.get(operator_name)
        if not op_func:
            return False, {"error": f"Invalid operator: {operator_name}"}
        
        triggered = op_func(actual_value, threshold_value)
        
        evidence = {
            "field": field,
            "actual_value": str(actual_value),
            "threshold": str(threshold_value),
            "operator": operator_name,
            "triggered": triggered
        }
        
        return triggered, evidence
    
    @classmethod
    def _evaluate_velocity_rule(
        cls,
        parameters: Dict[str, Any],
        velocity_stats: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate velocity-based rule"""
        metric = parameters.get("metric", "transaction_count")
        window = parameters.get("window", "hour")  # hour, day, week
        threshold = parameters.get("threshold")
        
        # Get actual value based on window
        if metric == "transaction_count":
            key = f"transactions_last_{window}"
        else:  # amount
            key = f"amount_last_{window}"
        
        actual_value = velocity_stats.get(key, 0)
        
        triggered = actual_value > threshold
        
        evidence = {
            "metric": metric,
            "window": window,
            "actual_value": actual_value,
            "threshold": threshold,
            "triggered": triggered
        }
        
        return triggered, evidence
    
    @classmethod
    def _evaluate_behavioral_rule(
        cls,
        parameters: Dict[str, Any],
        features: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate behavioral anomaly rule"""
        check_type = parameters.get("check_type")
        
        triggered = False
        evidence = {"check_type": check_type}
        
        if check_type == "new_merchant":
            triggered = features.get("is_new_merchant", False)
            evidence["is_new_merchant"] = triggered
            
        elif check_type == "new_device":
            triggered = features.get("is_new_device", False)
            evidence["is_new_device"] = triggered
            
        elif check_type == "unusual_location":
            triggered = features.get("is_unusual_location", False)
            evidence["is_unusual_location"] = triggered
            
        elif check_type == "unusual_time":
            triggered = features.get("is_night_transaction", False)
            evidence["is_night_transaction"] = triggered
            
        elif check_type == "amount_deviation":
            deviation = abs(features.get("amount_deviation_from_avg", 0))
            threshold = parameters.get("threshold", 200)  # 200% deviation
            triggered = deviation > threshold
            evidence["deviation_percent"] = deviation
            evidence["threshold"] = threshold
        
        evidence["triggered"] = triggered
        return triggered, evidence
    
    @classmethod
    def _evaluate_geographic_rule(
        cls,
        parameters: Dict[str, Any],
        transaction: Transaction,
        context: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate geographic-based rule"""
        check_type = parameters.get("check_type")
        
        triggered = False
        evidence = {"check_type": check_type}
        
        if check_type == "foreign_country":
            # Check if transaction is from foreign country
            account_country = context.get("account_country")
            txn_country = transaction.transaction_country
            triggered = account_country and txn_country and account_country != txn_country
            evidence["account_country"] = account_country
            evidence["transaction_country"] = txn_country
            
        elif check_type == "high_risk_country":
            high_risk_countries = parameters.get("countries", [])
            triggered = transaction.transaction_country in high_risk_countries
            evidence["transaction_country"] = transaction.transaction_country
            evidence["high_risk_countries"] = high_risk_countries
            
        elif check_type == "impossible_travel":
            # Check if transaction location is impossible based on time/distance
            distance_km = context.get("distance_from_last_transaction", 0)
            time_hours = context.get("hours_since_last_transaction", 24)
            max_speed_kmh = parameters.get("max_speed_kmh", 900)  # ~speed of aircraft
            
            if time_hours > 0:
                required_speed = distance_km / time_hours
                triggered = required_speed > max_speed_kmh
                evidence["distance_km"] = distance_km
                evidence["time_hours"] = time_hours
                evidence["required_speed_kmh"] = required_speed
                evidence["max_allowed_speed"] = max_speed_kmh
        
        evidence["triggered"] = triggered
        return triggered, evidence
    
    @classmethod
    def _evaluate_merchant_rule(
        cls,
        parameters: Dict[str, Any],
        transaction: Transaction,
        context: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate merchant-related rule"""
        check_type = parameters.get("check_type")
        
        triggered = False
        evidence = {"check_type": check_type}
        
        if check_type == "blacklisted_merchant":
            blacklist = parameters.get("merchant_ids", [])
            triggered = transaction.merchant_id in blacklist
            evidence["merchant_id"] = transaction.merchant_id
            
        elif check_type == "high_risk_category":
            high_risk_categories = parameters.get("categories", [])
            triggered = transaction.merchant_category in high_risk_categories
            evidence["merchant_category"] = transaction.merchant_category
        
        evidence["triggered"] = triggered
        return triggered, evidence
    
    @classmethod
    def _evaluate_device_rule(
        cls,
        parameters: Dict[str, Any],
        transaction: Transaction,
        context: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate device-related rule"""
        check_type = parameters.get("check_type")
        
        triggered = False
        evidence = {"check_type": check_type}
        
        if check_type == "new_device":
            known_devices = context.get("known_devices", set())
            triggered = transaction.device_id not in known_devices
            evidence["device_id"] = transaction.device_id
            
        elif check_type == "suspicious_device":
            suspicious_devices = parameters.get("device_ids", [])
            triggered = transaction.device_id in suspicious_devices
            evidence["device_id"] = transaction.device_id
        
        evidence["triggered"] = triggered
        return triggered, evidence
    
    @classmethod
    def _evaluate_pattern_rule(
        cls,
        parameters: Dict[str, Any],
        transaction: Transaction,
        context: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate pattern-based rule"""
        pattern_type = parameters.get("pattern_type")
        
        triggered = False
        evidence = {"pattern_type": pattern_type}
        
        if pattern_type == "multiple_failed_then_success":
            failed_count = context.get("recent_failed_transactions", 0)
            threshold = parameters.get("failed_threshold", 3)
            triggered = failed_count >= threshold and transaction.status == "completed"
            evidence["failed_count"] = failed_count
            evidence["threshold"] = threshold
            
        elif pattern_type == "rapid_successive_transactions":
            recent_count = context.get("transactions_last_5_minutes", 0)
            threshold = parameters.get("threshold", 5)
            triggered = recent_count >= threshold
            evidence["recent_count"] = recent_count
            evidence["threshold"] = threshold
        
        evidence["triggered"] = triggered
        return triggered, evidence
    
    @classmethod
    def evaluate_all_rules(
        cls,
        rules: List[FraudRule],
        transaction: Transaction,
        features: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Evaluate all rules against a transaction
        
        Returns:
            Dictionary containing triggered rules and evidence
        """
        triggered_rules = []
        rule_evidence = []
        rule_score = 0
        
        for rule in rules:
            triggered, evidence = cls.evaluate_rule(
                rule, transaction, features, context
            )
            
            if triggered:
                triggered_rules.append({
                    "rule_id": rule.id,
                    "rule_code": rule.rule_code,
                    "rule_name": rule.name,
                    "severity": rule.severity,
                    "risk_weight": float(rule.risk_weight)
                })
                
                rule_evidence.append({
                    "rule_code": rule.rule_code,
                    "evidence": evidence
                })
                
                # Add to rule score
                rule_score += float(rule.risk_weight) * 10
        
        return {
            "triggered_rules": triggered_rules,
            "rule_evidence": rule_evidence,
            "rule_score": min(rule_score, 100),  # Cap at 100
            "rules_evaluated": len(rules),
            "rules_triggered": len(triggered_rules)
        }
