"""
ML Model Training Script
Trains fraud detection and anomaly detection models
"""
import asyncio
import sys
import argparse
from pathlib import Path
from datetime import datetime, timedelta
import pickle
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score
)
import joblib

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.models.transaction import Transaction, TransactionFeature
from app.ml.feature_engineering.transaction_features import TransactionFeatureEngineer


class MLModelTrainer:
    """Train and evaluate fraud detection models"""
    
    def __init__(self, output_dir: str = "ml/artifacts"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.feature_engineer = TransactionFeatureEngineer()
        
    async def load_training_data(self, session: AsyncSession, min_date: datetime = None) -> pd.DataFrame:
        """Load transaction data from database"""
        print("📥 Loading transaction data...")
        
        # Build query
        query = select(Transaction)
        if min_date:
            query = query.where(Transaction.transaction_timestamp >= min_date)
        
        result = await session.execute(query)
        transactions = result.scalars().all()
        
        if len(transactions) < settings.ML_MIN_TRAINING_SAMPLES:
            raise ValueError(
                f"Insufficient training data. Found {len(transactions)} transactions, "
                f"need at least {settings.ML_MIN_TRAINING_SAMPLES}"
            )
        
        print(f"✓ Loaded {len(transactions)} transactions")
        
        # Convert to DataFrame
        data = []
        for txn in transactions:
            data.append({
                'transaction_id': txn.transaction_id,
                'amount': txn.amount,
                'transaction_type': txn.transaction_type,
                'merchant_category': txn.merchant_category,
                'card_present': txn.card_present,
                'location_country': txn.location_country,
                'transaction_timestamp': txn.transaction_timestamp,
                'is_fraudulent': txn.is_fraudulent or False,
            })
        
        df = pd.DataFrame(data)
        print(f"  Fraud cases: {df['is_fraudulent'].sum()} ({df['is_fraudulent'].mean()*100:.2f}%)")
        
        return df
    
    async def engineer_features(self, df: pd.DataFrame, session: AsyncSession) -> pd.DataFrame:
        """Engineer features for model training"""
        print("🔧 Engineering features...")
        
        feature_list = []
        
        for idx, row in df.iterrows():
            # Create mock transaction dict for feature engineering
            transaction_dict = {
                'transaction_id': row['transaction_id'],
                'amount': row['amount'],
                'transaction_type': row['transaction_type'],
                'merchant_category': row['merchant_category'],
                'transaction_timestamp': row['transaction_timestamp'],
                'card_present': row['card_present'],
                'location_country': row['location_country'],
            }
            
            # Engineer features (simplified for training)
            features = {
                # Temporal features
                'hour_of_day': row['transaction_timestamp'].hour,
                'day_of_week': row['transaction_timestamp'].weekday(),
                'is_weekend': 1 if row['transaction_timestamp'].weekday() >= 5 else 0,
                
                # Amount features
                'amount': row['amount'],
                'amount_log': np.log1p(row['amount']),
                
                # Transaction type (one-hot encoded)
                'type_purchase': 1 if row['transaction_type'] == 'purchase' else 0,
                'type_withdrawal': 1 if row['transaction_type'] == 'withdrawal' else 0,
                'type_transfer': 1 if row['transaction_type'] == 'transfer' else 0,
                
                # Merchant category (one-hot encoded)
                'category_retail': 1 if row['merchant_category'] == 'retail' else 0,
                'category_online': 1 if row['merchant_category'] == 'online' else 0,
                'category_travel': 1 if row['merchant_category'] == 'travel' else 0,
                
                # Card presence
                'card_present': 1 if row['card_present'] else 0,
                
                # Target
                'is_fraudulent': row['is_fraudulent'],
            }
            
            feature_list.append(features)
            
            if (idx + 1) % 1000 == 0:
                print(f"  Processed {idx + 1} transactions...")
        
        features_df = pd.DataFrame(feature_list)
        print(f"✓ Engineered {len(features_df.columns) - 1} features")
        
        return features_df
    
    def train_fraud_classifier(self, X_train, X_test, y_train, y_test):
        """Train Random Forest fraud classifier"""
        print("\n🌲 Training Random Forest Classifier...")
        
        # Train model
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'  # Handle imbalanced data
        )
        
        model.fit(X_train, y_train)
        print("✓ Model training complete")
        
        # Evaluate
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        
        print("\n📊 Fraud Classifier Performance:")
        print(classification_report(y_test, y_pred, target_names=['Normal', 'Fraud']))
        
        # Calculate metrics
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_test, y_pred, average='binary'
        )
        auc = roc_auc_score(y_test, y_proba)
        
        print(f"\nPrecision: {precision:.3f}")
        print(f"Recall: {recall:.3f}")
        print(f"F1-Score: {f1:.3f}")
        print(f"ROC-AUC: {auc:.3f}")
        
        # Feature importance
        feature_importance = pd.DataFrame({
            'feature': X_train.columns,
            'importance': model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print("\n🔝 Top 10 Important Features:")
        print(feature_importance.head(10).to_string(index=False))
        
        metrics = {
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'roc_auc': float(auc),
            'training_samples': len(X_train),
            'test_samples': len(X_test),
        }
        
        return model, metrics
    
    def train_anomaly_detector(self, X_train, X_test):
        """Train Isolation Forest anomaly detector"""
        print("\n🌳 Training Isolation Forest Anomaly Detector...")
        
        # Train model
        model = IsolationForest(
            n_estimators=100,
            contamination=0.05,  # Expected fraud rate
            random_state=42,
            n_jobs=-1
        )
        
        model.fit(X_train)
        print("✓ Model training complete")
        
        # Evaluate (anomaly scores)
        train_scores = model.decision_function(X_train)
        test_scores = model.decision_function(X_test)
        
        print(f"\n📊 Anomaly Detector Statistics:")
        print(f"Train anomaly score: mean={train_scores.mean():.3f}, std={train_scores.std():.3f}")
        print(f"Test anomaly score: mean={test_scores.mean():.3f}, std={test_scores.std():.3f}")
        
        metrics = {
            'train_mean_score': float(train_scores.mean()),
            'train_std_score': float(train_scores.std()),
            'test_mean_score': float(test_scores.mean()),
            'test_std_score': float(test_scores.std()),
            'training_samples': len(X_train),
        }
        
        return model, metrics
    
    def save_model(self, model, model_name: str, metrics: dict, version: int = 1):
        """Save trained model and metadata"""
        # Save model
        model_path = self.output_dir / f"{model_name}_v{version}.joblib"
        joblib.dump(model, model_path)
        print(f"✓ Saved model to {model_path}")
        
        # Save metrics
        metrics_path = self.output_dir / f"{model_name}_v{version}_metrics.json"
        metrics['version'] = version
        metrics['trained_at'] = datetime.now().isoformat()
        metrics['model_name'] = model_name
        
        with open(metrics_path, 'w') as f:
            json.dump(metrics, f, indent=2)
        print(f"✓ Saved metrics to {metrics_path}")
        
        return model_path, metrics_path


async def train_models(lookback_days: int = 90, model_type: str = 'all', version: int = 1):
    """Main training function"""
    print("=" * 60)
    print("BankShield AI - ML Model Training")
    print("=" * 60)
    print(f"Model Type: {model_type}")
    print(f"Lookback Days: {lookback_days}")
    print(f"Version: {version}")
    print()
    
    # Create async engine
    database_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(database_url, echo=False)
    
    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    trainer = MLModelTrainer(settings.ML_MODEL_PATH)
    
    try:
        async with async_session_factory() as session:
            # Load data
            min_date = datetime.now() - timedelta(days=lookback_days)
            df = await trainer.load_training_data(session, min_date)
            
            # Engineer features
            features_df = await trainer.engineer_features(df, session)
            
            # Prepare train/test split
            print("\n📊 Preparing train/test split...")
            X = features_df.drop('is_fraudulent', axis=1)
            y = features_df['is_fraudulent']
            
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            print(f"✓ Train set: {len(X_train)} samples")
            print(f"✓ Test set: {len(X_test)} samples")
            
            # Normalize features
            print("\n🔄 Normalizing features...")
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            # Convert back to DataFrame for feature names
            X_train_scaled = pd.DataFrame(X_train_scaled, columns=X_train.columns)
            X_test_scaled = pd.DataFrame(X_test_scaled, columns=X_test.columns)
            
            # Save scaler
            scaler_path = trainer.output_dir / f"feature_scaler_v{version}.joblib"
            joblib.dump(scaler, scaler_path)
            joblib.dump(X_train.columns.tolist(), trainer.output_dir / f"feature_names_v{version}.joblib")
            print(f"✓ Saved scaler to {scaler_path}")
            
            # Train models
            if model_type in ['all', 'classifier']:
                classifier, classifier_metrics = trainer.train_fraud_classifier(
                    X_train_scaled, X_test_scaled, y_train, y_test
                )
                trainer.save_model(classifier, 'fraud_classifier', classifier_metrics, version)
            
            if model_type in ['all', 'anomaly']:
                anomaly_detector, anomaly_metrics = trainer.train_anomaly_detector(
                    X_train_scaled, X_test_scaled
                )
                trainer.save_model(anomaly_detector, 'anomaly_detector', anomaly_metrics, version)
            
            print("\n" + "=" * 60)
            print("✅ Model training completed successfully!")
            print("=" * 60)
            
    except Exception as e:
        print(f"❌ Error training models: {e}")
        raise
    finally:
        await engine.dispose()


def main():
    parser = argparse.ArgumentParser(description='Train fraud detection ML models')
    parser.add_argument('--lookback-days', type=int, default=90, help='Days of historical data to use')
    parser.add_argument('--model', type=str, default='all', choices=['all', 'classifier', 'anomaly'],
                       help='Model type to train')
    parser.add_argument('--version', type=int, default=1, help='Model version number')
    
    args = parser.parse_args()
    
    asyncio.run(train_models(
        lookback_days=args.lookback_days,
        model_type=args.model,
        version=args.version
    ))


if __name__ == "__main__":
    main()
