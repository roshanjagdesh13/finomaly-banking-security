"""
ML Model Evaluation Script
Evaluates trained models on test data and generates performance reports
"""
import asyncio
import sys
import argparse
from pathlib import Path
from datetime import datetime, timedelta
import json

import numpy as np
import pandas as pd
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
    roc_auc_score,
    average_precision_score
)
import joblib

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.models.transaction import Transaction


class ModelEvaluator:
    """Evaluate trained ML models"""
    
    def __init__(self, model_dir: str = "ml/artifacts"):
        self.model_dir = Path(model_dir)
        
    def load_model(self, model_name: str, version: int):
        """Load a trained model"""
        model_path = self.model_dir / f"{model_name}_v{version}.joblib"
        
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        
        return joblib.load(model_path)
    
    def load_metrics(self, model_name: str, version: int):
        """Load model training metrics"""
        metrics_path = self.model_dir / f"{model_name}_v{version}_metrics.json"
        
        if not metrics_path.exists():
            return {}
        
        with open(metrics_path, 'r') as f:
            return json.load(f)
    
    def evaluate_classifier(self, model, scaler, X_test, y_test):
        """Evaluate fraud classifier"""
        print("\n📊 Evaluating Fraud Classifier...")
        
        # Scale features
        X_test_scaled = scaler.transform(X_test)
        
        # Predictions
        y_pred = model.predict(X_test_scaled)
        y_proba = model.predict_proba(X_test_scaled)[:, 1]
        
        # Classification report
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred, target_names=['Normal', 'Fraud']))
        
        # Confusion matrix
        cm = confusion_matrix(y_test, y_pred)
        print("\nConfusion Matrix:")
        print(f"                Predicted Normal  Predicted Fraud")
        print(f"Actual Normal   {cm[0][0]:<17} {cm[0][1]}")
        print(f"Actual Fraud    {cm[1][0]:<17} {cm[1][1]}")
        
        # Calculate additional metrics
        tn, fp, fn, tp = cm.ravel()
        
        specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
        false_positive_rate = fp / (fp + tn) if (fp + tn) > 0 else 0
        false_negative_rate = fn / (fn + tp) if (fn + tp) > 0 else 0
        
        # ROC AUC
        roc_auc = roc_auc_score(y_test, y_proba)
        avg_precision = average_precision_score(y_test, y_proba)
        
        print(f"\n🎯 Performance Metrics:")
        print(f"ROC-AUC Score: {roc_auc:.4f}")
        print(f"Average Precision: {avg_precision:.4f}")
        print(f"Specificity: {specificity:.4f}")
        print(f"False Positive Rate: {false_positive_rate:.4f}")
        print(f"False Negative Rate: {false_negative_rate:.4f}")
        
        # Check against thresholds
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        print(f"\n✅ Threshold Checks:")
        print(f"Precision: {precision:.4f} (min: {settings.ML_MIN_PRECISION})")
        print(f"Recall: {recall:.4f} (min: {settings.ML_MIN_RECALL})")
        print(f"F1-Score: {f1:.4f} (min: {settings.ML_MIN_F1_SCORE})")
        
        passed = True
        if precision < settings.ML_MIN_PRECISION:
            print(f"⚠️  Precision below threshold!")
            passed = False
        if recall < settings.ML_MIN_RECALL:
            print(f"⚠️  Recall below threshold!")
            passed = False
        if f1 < settings.ML_MIN_F1_SCORE:
            print(f"⚠️  F1-Score below threshold!")
            passed = False
        
        if passed:
            print("✅ All metrics meet minimum thresholds!")
        
        return {
            'roc_auc': float(roc_auc),
            'average_precision': float(avg_precision),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'specificity': float(specificity),
            'false_positive_rate': float(false_positive_rate),
            'false_negative_rate': float(false_negative_rate),
            'true_positives': int(tp),
            'true_negatives': int(tn),
            'false_positives': int(fp),
            'false_negatives': int(fn),
            'meets_thresholds': passed,
        }
    
    def evaluate_anomaly_detector(self, model, scaler, X_test, y_test):
        """Evaluate anomaly detector"""
        print("\n📊 Evaluating Anomaly Detector...")
        
        # Scale features
        X_test_scaled = scaler.transform(X_test)
        
        # Anomaly scores (lower score = more anomalous)
        scores = model.decision_function(X_test_scaled)
        predictions = model.predict(X_test_scaled)  # -1 for anomalies, 1 for normal
        
        # Convert predictions to binary (1 = anomaly, 0 = normal)
        y_pred = (predictions == -1).astype(int)
        
        # Statistics
        print(f"\nAnomaly Scores:")
        print(f"  Mean: {scores.mean():.4f}")
        print(f"  Std: {scores.std():.4f}")
        print(f"  Min: {scores.min():.4f}")
        print(f"  Max: {scores.max():.4f}")
        
        print(f"\nDetected Anomalies: {y_pred.sum()} ({y_pred.sum()/len(y_pred)*100:.2f}%)")
        print(f"Actual Fraud: {y_test.sum()} ({y_test.sum()/len(y_test)*100:.2f}%)")
        
        # Confusion matrix
        cm = confusion_matrix(y_test, y_pred)
        print("\nConfusion Matrix:")
        print(f"                Predicted Normal  Predicted Anomaly")
        print(f"Actual Normal   {cm[0][0]:<17} {cm[0][1]}")
        print(f"Actual Fraud    {cm[1][0]:<17} {cm[1][1]}")
        
        return {
            'mean_score': float(scores.mean()),
            'std_score': float(scores.std()),
            'anomalies_detected': int(y_pred.sum()),
            'anomaly_rate': float(y_pred.sum() / len(y_pred)),
        }
    
    def save_evaluation_report(self, report: dict, output_file: str):
        """Save evaluation report to JSON"""
        report['evaluated_at'] = datetime.now().isoformat()
        
        output_path = self.model_dir / output_file
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n✓ Saved evaluation report to {output_path}")


async def load_test_data(session: AsyncSession, lookback_days: int = 90):
    """Load test data from database"""
    print("📥 Loading test data...")
    
    min_date = datetime.now() - timedelta(days=lookback_days)
    query = select(Transaction).where(Transaction.transaction_timestamp >= min_date)
    
    result = await session.execute(query)
    transactions = result.scalars().all()
    
    print(f"✓ Loaded {len(transactions)} transactions")
    
    # Convert to features (simplified)
    data = []
    for txn in transactions:
        features = {
            'hour_of_day': txn.transaction_timestamp.hour,
            'day_of_week': txn.transaction_timestamp.weekday(),
            'is_weekend': 1 if txn.transaction_timestamp.weekday() >= 5 else 0,
            'amount': txn.amount,
            'amount_log': np.log1p(txn.amount),
            'type_purchase': 1 if txn.transaction_type == 'purchase' else 0,
            'type_withdrawal': 1 if txn.transaction_type == 'withdrawal' else 0,
            'type_transfer': 1 if txn.transaction_type == 'transfer' else 0,
            'category_retail': 1 if txn.merchant_category == 'retail' else 0,
            'category_online': 1 if txn.merchant_category == 'online' else 0,
            'category_travel': 1 if txn.merchant_category == 'travel' else 0,
            'card_present': 1 if txn.card_present else 0,
            'is_fraudulent': txn.is_fraudulent or False,
        }
        data.append(features)
    
    df = pd.DataFrame(data)
    X = df.drop('is_fraudulent', axis=1)
    y = df['is_fraudulent']
    
    return X, y


async def evaluate_models(version: int = 1, lookback_days: int = 90):
    """Main evaluation function"""
    print("=" * 60)
    print("BankShield AI - Model Evaluation")
    print("=" * 60)
    print(f"Model Version: {version}")
    print(f"Lookback Days: {lookback_days}")
    print()
    
    # Create async engine
    database_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(database_url, echo=False)
    
    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    evaluator = ModelEvaluator()
    
    try:
        async with async_session_factory() as session:
            # Load test data
            X_test, y_test = await load_test_data(session, lookback_days)
            
            print(f"Test set size: {len(X_test)}")
            print(f"Fraud cases: {y_test.sum()} ({y_test.sum()/len(y_test)*100:.2f}%)")
            
            # Load models
            print("\n📦 Loading models...")
            classifier = evaluator.load_model('fraud_classifier', version)
            anomaly_detector = evaluator.load_model('anomaly_detector', version)
            scaler = evaluator.load_model('feature_scaler', version)
            print("✓ Models loaded")
            
            # Load training metrics
            classifier_train_metrics = evaluator.load_metrics('fraud_classifier', version)
            anomaly_train_metrics = evaluator.load_metrics('anomaly_detector', version)
            
            # Evaluate classifier
            classifier_eval = evaluator.evaluate_classifier(classifier, scaler, X_test, y_test)
            
            # Evaluate anomaly detector
            anomaly_eval = evaluator.evaluate_anomaly_detector(anomaly_detector, scaler, X_test, y_test)
            
            # Create comprehensive report
            report = {
                'version': version,
                'evaluation_date': datetime.now().isoformat(),
                'test_samples': len(X_test),
                'fraud_rate': float(y_test.sum() / len(y_test)),
                'classifier': {
                    'training_metrics': classifier_train_metrics,
                    'evaluation_metrics': classifier_eval,
                },
                'anomaly_detector': {
                    'training_metrics': anomaly_train_metrics,
                    'evaluation_metrics': anomaly_eval,
                },
            }
            
            # Save report
            evaluator.save_evaluation_report(report, f'model_evaluation_v{version}.json')
            
            print("\n" + "=" * 60)
            print("✅ Model evaluation completed!")
            print("=" * 60)
            
    except Exception as e:
        print(f"❌ Error evaluating models: {e}")
        raise
    finally:
        await engine.dispose()


def main():
    parser = argparse.ArgumentParser(description='Evaluate trained fraud detection models')
    parser.add_argument('--version', type=int, default=1, help='Model version to evaluate')
    parser.add_argument('--lookback-days', type=int, default=90, help='Days of test data to use')
    
    args = parser.parse_args()
    
    asyncio.run(evaluate_models(
        version=args.version,
        lookback_days=args.lookback_days
    ))


if __name__ == "__main__":
    main()
