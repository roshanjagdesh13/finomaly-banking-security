"""
ML Model Inference Service
Loads trained models and performs fraud predictions
"""
import os
import joblib
import numpy as np
from typing import Dict, Any, Optional, Tuple
from pathlib import Path

from app.core.config import settings


class MLInferenceService:
    """
    Machine Learning inference service
    Loads and uses trained models for fraud detection
    """
    
    def __init__(self):
        self.fraud_classifier = None
        self.anomaly_detector = None
        self.feature_scaler = None
        self.model_version = None
        self.feature_names = None
        
        # Try to load models
        self._load_models()
    
    def _load_models(self) -> None:
        """Load trained models from disk"""
        model_path = Path(settings.ML_MODEL_PATH)
        version = settings.ML_ARTIFACT_VERSION
        suffix = "latest" if version is None else f"v{version}"
        
        if not model_path.exists():
            print(f"Warning: Model path {model_path} does not exist")
            return
        
        try:
            if version is not None:
                required = ("feature_scaler", "feature_names")
                if not all((model_path / f"{name}_{suffix}.joblib").is_file() for name in required):
                    print(f"Warning: Missing preprocessing artifacts for model version {version}")
                    return

            # Load fraud classifier
            classifier_path = model_path / f"fraud_classifier_{suffix}.joblib"
            if classifier_path.exists():
                self.fraud_classifier = joblib.load(classifier_path)
                print("✓ Loaded fraud classifier")
            
            # Load anomaly detector
            anomaly_path = model_path / f"anomaly_detector_{suffix}.joblib"
            if anomaly_path.exists():
                self.anomaly_detector = joblib.load(anomaly_path)
                print("✓ Loaded anomaly detector")
            
            # Load feature scaler
            scaler_path = model_path / f"feature_scaler_{suffix}.joblib"
            if scaler_path.exists():
                self.feature_scaler = joblib.load(scaler_path)
                print("✓ Loaded feature scaler")
            
            # Load feature names
            features_path = model_path / f"feature_names_{suffix}.joblib"
            if features_path.exists():
                self.feature_names = joblib.load(features_path)
                print(f"✓ Loaded {len(self.feature_names)} feature names")
            
            if version is not None and self.feature_names and self.is_available():
                self.model_version = version
        except Exception as e:
            self.fraud_classifier = None
            self.anomaly_detector = None
            self.feature_scaler = None
            self.feature_names = None
            print(f"Warning: Could not load ML models: {e}")
    
    def predict_fraud(
        self,
        features: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Predict fraud probability using classifier
        
        Args:
            features: Transaction features dictionary
            
        Returns:
            Prediction results or None if model not available
        """
        if not self.fraud_classifier or not self.feature_names:
            return None
        
        try:
            # Prepare feature vector
            feature_vector = self._prepare_feature_vector(features)
            
            # Scale features if scaler available
            if self.feature_scaler:
                feature_vector = self.feature_scaler.transform([feature_vector])
            else:
                feature_vector = [feature_vector]
            
            # Predict
            prediction = self.fraud_classifier.predict(feature_vector)[0]
            probabilities = self.fraud_classifier.predict_proba(feature_vector)[0]
            
            # Get fraud probability (assuming class 1 is fraud)
            fraud_probability = probabilities[1] if len(probabilities) > 1 else probabilities[0]
            
            return {
                "prediction": int(prediction),
                "fraud_probability": float(fraud_probability),
                "legitimate_probability": float(probabilities[0]) if len(probabilities) > 1 else 1 - float(fraud_probability),
                "model_type": "fraud_classifier",
                "model_version": self.model_version
            }
            
        except Exception as e:
            print(f"Error in fraud prediction: {e}")
            return None
    
    def detect_anomaly(
        self,
        features: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Detect anomalies using unsupervised model
        
        Args:
            features: Transaction features dictionary
            
        Returns:
            Anomaly detection results or None if model not available
        """
        if not self.anomaly_detector or not self.feature_names:
            return None
        
        try:
            # Prepare feature vector
            feature_vector = self._prepare_feature_vector(features)
            
            # Scale features if scaler available
            if self.feature_scaler:
                feature_vector = self.feature_scaler.transform([feature_vector])
            else:
                feature_vector = [feature_vector]
            
            # Predict (-1 for anomaly, 1 for normal)
            prediction = self.anomaly_detector.predict(feature_vector)[0]
            
            # Get anomaly score (negative = more anomalous)
            anomaly_score = self.anomaly_detector.score_samples(feature_vector)[0]
            
            # Normalize score to 0-1 range (higher = more anomalous)
            # Typical scores range from -0.5 to 0.5
            normalized_score = 1 / (1 + np.exp(anomaly_score))
            
            return {
                "is_anomaly": prediction == -1,
                "anomaly_score": float(normalized_score),
                "raw_score": float(anomaly_score),
                "model_type": "anomaly_detector",
                "model_version": self.model_version
            }
            
        except Exception as e:
            print(f"Error in anomaly detection: {e}")
            return None
    
    def _prepare_feature_vector(self, features: Dict[str, Any]) -> list:
        """
        Prepare feature vector in correct order
        
        Args:
            features: Features dictionary
            
        Returns:
            Ordered feature list
        """
        if not self.feature_names:
            # Use all numeric features
            return [
                float(v) if isinstance(v, (int, float, bool)) else 0
                for v in features.values()
            ]
        
        # Prepare features in expected order
        feature_vector = []
        for feature_name in self.feature_names:
            value = features.get(feature_name, 0)
            
            # Convert to numeric
            if isinstance(value, bool):
                value = 1 if value else 0
            elif not isinstance(value, (int, float)):
                value = 0
            
            feature_vector.append(float(value))
        
        return feature_vector
    
    def is_available(self) -> bool:
        """Check if ML models are loaded and available"""
        return self.fraud_classifier is not None or self.anomaly_detector is not None
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about loaded models"""
        return {
            "fraud_classifier_loaded": self.fraud_classifier is not None,
            "anomaly_detector_loaded": self.anomaly_detector is not None,
            "feature_scaler_loaded": self.feature_scaler is not None,
            "num_features": len(self.feature_names) if self.feature_names else 0,
            "model_version": self.model_version,
            "is_available": self.is_available()
        }


# Global ML inference service instance
ml_inference_service = MLInferenceService()
