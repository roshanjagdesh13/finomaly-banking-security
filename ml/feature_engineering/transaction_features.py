"""
Transaction Feature Engineering
Computes ML features from transaction data for fraud detection
"""
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, Optional, List
import math


class TransactionFeatureEngineer:
    """
    Feature engineering for fraud detection
    Computes behavioral, temporal, and statistical features
    """
    
    @staticmethod
    def compute_temporal_features(transaction_timestamp: datetime) -> Dict[str, Any]:
        """
        Compute time-based features
        
        Returns:
            Dictionary of temporal features
        """
        hour = transaction_timestamp.hour
        day_of_week = transaction_timestamp.weekday()
        
        return {
            "hour_of_day": hour,
            "day_of_week": day_of_week,
            "is_weekend": day_of_week in [5, 6],
            "is_night_transaction": hour < 6 or hour >= 22,
            "is_business_hours": 9 <= hour < 17 and day_of_week < 5,
        }
    
    @staticmethod
    def compute_amount_features(
        amount: Decimal,
        account_stats: Dict[str, Decimal]
    ) -> Dict[str, Any]:
        """
        Compute amount-based features
        
        Args:
            amount: Transaction amount
            account_stats: Historical account statistics
            
        Returns:
            Dictionary of amount features
        """
        features = {}
        
        avg_amount = account_stats.get("avg_amount", Decimal("0"))
        median_amount = account_stats.get("median_amount", Decimal("0"))
        max_amount = account_stats.get("max_amount", Decimal("0"))
        std_amount = account_stats.get("std_amount", Decimal("0"))
        
        # Amount deviation from average
        if avg_amount > 0:
            features["amount_deviation_from_avg"] = float(
                (amount - avg_amount) / avg_amount * 100
            )
        else:
            features["amount_deviation_from_avg"] = 0.0
        
        # Amount ratio to max
        if max_amount > 0:
            features["amount_to_max_ratio"] = float(amount / max_amount)
        else:
            features["amount_to_max_ratio"] = 1.0
        
        # Z-score (standardized amount)
        if std_amount > 0:
            features["amount_zscore"] = float((amount - avg_amount) / std_amount)
        else:
            features["amount_zscore"] = 0.0
        
        # Amount normalized by log
        features["amount_log"] = math.log(float(amount) + 1)
        
        return features
    
    @staticmethod
    def compute_velocity_features(
        velocity_stats: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compute transaction velocity features
        
        Args:
            velocity_stats: Velocity statistics from different time windows
            
        Returns:
            Dictionary of velocity features
        """
        return {
            "transactions_last_hour": velocity_stats.get("transactions_last_hour", 0),
            "transactions_last_day": velocity_stats.get("transactions_last_day", 0),
            "transactions_last_week": velocity_stats.get("transactions_last_week", 0),
            "amount_last_hour": float(velocity_stats.get("amount_last_hour", 0)),
            "amount_last_day": float(velocity_stats.get("amount_last_day", 0)),
            "velocity_ratio_hour_to_day": (
                velocity_stats.get("transactions_last_hour", 0) / 
                max(velocity_stats.get("transactions_last_day", 1), 1)
            )
        }
    
    @staticmethod
    def compute_behavioral_features(
        merchant_id: Optional[str],
        device_id: Optional[str],
        location: Optional[Dict[str, Any]],
        historical_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compute behavioral anomaly features
        
        Args:
            merchant_id: Merchant identifier
            device_id: Device identifier
            location: Transaction location data
            historical_data: Historical patterns
            
        Returns:
            Dictionary of behavioral features
        """
        features = {}
        
        # Merchant familiarity
        known_merchants = historical_data.get("known_merchants", set())
        features["is_new_merchant"] = merchant_id not in known_merchants if merchant_id else False
        
        # Device familiarity
        known_devices = historical_data.get("known_devices", set())
        features["is_new_device"] = device_id not in known_devices if device_id else False
        
        # Location features
        if location and historical_data.get("typical_locations"):
            features["is_unusual_location"] = TransactionFeatureEngineer._check_unusual_location(
                location,
                historical_data["typical_locations"]
            )
            features["distance_from_last_km"] = TransactionFeatureEngineer._calculate_distance(
                location,
                historical_data.get("last_location")
            )
        else:
            features["is_unusual_location"] = False
            features["distance_from_last_km"] = 0.0
        
        return features
    
    @staticmethod
    def compute_account_features(
        account_age_days: int,
        total_transactions: int,
        days_since_last_transaction: Optional[int]
    ) -> Dict[str, Any]:
        """
        Compute account-level features
        
        Returns:
            Dictionary of account features
        """
        return {
            "account_age_days": account_age_days,
            "total_transactions": total_transactions,
            "days_since_last_transaction": days_since_last_transaction or 0,
            "is_new_account": account_age_days < 30,
            "transaction_frequency": total_transactions / max(account_age_days, 1)
        }
    
    @staticmethod
    def _check_unusual_location(
        current_location: Dict[str, Any],
        typical_locations: List[Dict[str, Any]]
    ) -> bool:
        """Check if location is unusual compared to typical patterns"""
        if not typical_locations:
            return True
        
        current_country = current_location.get("country")
        typical_countries = {loc.get("country") for loc in typical_locations}
        
        return current_country not in typical_countries
    
    @staticmethod
    def _calculate_distance(
        location1: Optional[Dict[str, Any]],
        location2: Optional[Dict[str, Any]]
    ) -> float:
        """
        Calculate distance between two locations in kilometers
        Uses Haversine formula
        """
        if not location1 or not location2:
            return 0.0
        
        lat1 = location1.get("latitude")
        lon1 = location1.get("longitude")
        lat2 = location2.get("latitude")
        lon2 = location2.get("longitude")
        
        if not all([lat1, lon1, lat2, lon2]):
            return 0.0
        
        # Haversine formula
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad = math.radians(float(lat1))
        lat2_rad = math.radians(float(lat2))
        delta_lat = math.radians(float(lat2) - float(lat1))
        delta_lon = math.radians(float(lon2) - float(lon1))
        
        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distance = R * c
        return round(distance, 2)
    
    @classmethod
    def engineer_all_features(
        cls,
        transaction_data: Dict[str, Any],
        account_stats: Dict[str, Any],
        velocity_stats: Dict[str, Any],
        historical_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compute all features for a transaction
        
        Args:
            transaction_data: Current transaction data
            account_stats: Account statistics
            velocity_stats: Velocity metrics
            historical_data: Historical patterns
            
        Returns:
            Complete feature dictionary
        """
        features = {}
        
        # Temporal features
        features.update(cls.compute_temporal_features(
            transaction_data["transaction_timestamp"]
        ))
        
        # Amount features
        features.update(cls.compute_amount_features(
            transaction_data["amount"],
            account_stats
        ))
        
        # Velocity features
        features.update(cls.compute_velocity_features(velocity_stats))
        
        # Behavioral features
        features.update(cls.compute_behavioral_features(
            transaction_data.get("merchant_id"),
            transaction_data.get("device_id"),
            {
                "country": transaction_data.get("transaction_country"),
                "latitude": transaction_data.get("latitude"),
                "longitude": transaction_data.get("longitude")
            },
            historical_data
        ))
        
        # Account features
        features.update(cls.compute_account_features(
            historical_data.get("account_age_days", 0),
            historical_data.get("total_transactions", 0),
            historical_data.get("days_since_last_transaction")
        ))
        
        # Add raw amount for ML models
        features["amount"] = float(transaction_data["amount"])
        
        return features
