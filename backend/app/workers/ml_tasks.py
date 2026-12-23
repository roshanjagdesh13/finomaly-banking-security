"""
Machine Learning Background Tasks
Model training, evaluation, and feature engineering
"""
import asyncio
from datetime import datetime, timedelta
from pathlib import Path

from app.workers.celery_app import celery_app
from app.core.config import settings


@celery_app.task(name='app.workers.ml_tasks.retrain_models')
def retrain_models(lookback_days: int = 90):
    """
    Retrain ML models with latest data
    
    Args:
        lookback_days: Days of historical data to use for training
        
    Returns:
        Training results and metrics
    """
    import subprocess
    
    try:
        # Run training script
        result = subprocess.run(
            [
                'python',
                'scripts/train_models.py',
                '--lookback-days', str(lookback_days),
                '--model', 'all'
            ],
            cwd='backend',
            capture_output=True,
            text=True,
            timeout=3600  # 1 hour timeout
        )
        
        return {
            'status': 'success' if result.returncode == 0 else 'failed',
            'stdout': result.stdout,
            'stderr': result.stderr,
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }


@celery_app.task(name='app.workers.ml_tasks.evaluate_model_performance')
def evaluate_model_performance(version: int = 1):
    """
    Evaluate ML model performance on recent data
    
    Args:
        version: Model version to evaluate
        
    Returns:
        Evaluation metrics
    """
    import subprocess
    
    try:
        result = subprocess.run(
            [
                'python',
                'scripts/evaluate_models.py',
                '--version', str(version),
                '--lookback-days', '30'
            ],
            cwd='backend',
            capture_output=True,
            text=True,
            timeout=1800  # 30 minutes
        )
        
        return {
            'status': 'success' if result.returncode == 0 else 'failed',
            'stdout': result.stdout,
            'stderr': result.stderr,
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }


@celery_app.task(name='app.workers.ml_tasks.generate_feature_importance_report')
def generate_feature_importance_report():
    """
    Generate feature importance analysis for current model
    
    Returns:
        Feature importance rankings
    """
    import joblib
    import json
    
    try:
        model_path = Path(settings.ML_MODEL_PATH) / 'fraud_classifier_v1.joblib'
        
        if not model_path.exists():
            return {
                'status': 'error',
                'error': 'Model not found',
                'timestamp': datetime.utcnow().isoformat()
            }
        
        # Load model
        model = joblib.load(model_path)
        
        # Get feature importance (for tree-based models)
        if hasattr(model, 'feature_importances_'):
            # Would need feature names from training
            feature_names = [f'feature_{i}' for i in range(len(model.feature_importances_))]
            importance_dict = dict(zip(feature_names, model.feature_importances_.tolist()))
            
            # Sort by importance
            sorted_features = sorted(
                importance_dict.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            return {
                'status': 'success',
                'top_features': sorted_features[:20],
                'timestamp': datetime.utcnow().isoformat()
            }
        else:
            return {
                'status': 'error',
                'error': 'Model does not support feature importance',
                'timestamp': datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }


@celery_app.task(name='app.workers.ml_tasks.batch_predict_fraud')
def batch_predict_fraud(transaction_ids: list):
    """
    Run batch ML predictions for multiple transactions
    
    Args:
        transaction_ids: List of transaction UUIDs
        
    Returns:
        Prediction results
    """
    async def _process():
        from app.core.database import async_session_maker
        from app.ml.inference import MLInferenceService
        from app.ml.model_features import model_features
        from sqlalchemy import select
        from app.models.transaction import Transaction
        
        async with async_session_maker() as session:
            ml_service = MLInferenceService()
            
            results = []
            for txn_id in transaction_ids:
                result = await session.execute(
                    select(Transaction).where(Transaction.transaction_id == txn_id)
                )
                transaction = result.scalar_one_or_none()
                
                if transaction:
                    try:
                        if not settings.ML_MODELS_ENABLED or not ml_service.is_available():
                            results.append({"transaction_id": txn_id, "status": "not_assessed"})
                        else:
                            prediction = ml_service.predict_fraud(model_features(transaction))
                            results.append({
                                "transaction_id": txn_id,
                                "status": "assessed" if prediction is not None else "not_assessed",
                                "prediction": prediction
                            })
                    except Exception as e:
                        results.append({
                            'transaction_id': txn_id,
                            'error': str(e)
                        })
            
            return {
                'status': 'success' if results and all(r.get('status') == 'assessed' for r in results) else 'incomplete',
                'predictions': results,
                'total_processed': len(results),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())


@celery_app.task(name='app.workers.ml_tasks.update_model_metrics')
def update_model_metrics():
    """
    Update model performance metrics in database
    Tracks model accuracy, precision, recall over time
    """
    async def _process():
        from app.core.database import async_session_maker
        from app.models.ml_model import MLModel
        from sqlalchemy import select
        import joblib
        
        async with async_session_maker() as session:
            # Load current model metadata
            model_path = Path(settings.ML_MODEL_PATH) / 'fraud_classifier_v1_metrics.json'
            
            if not model_path.exists():
                return {
                    'status': 'error',
                    'error': 'Metrics file not found'
                }
            
            import json
            with open(model_path, 'r') as f:
                metrics = json.load(f)
            
            # Update or create model record
            result = await session.execute(
                select(MLModel).where(MLModel.model_name == 'fraud_classifier')
            )
            model_record = result.scalar_one_or_none()
            
            if model_record:
                model_record.accuracy = metrics.get('precision', 0)
                model_record.precision = metrics.get('precision', 0)
                model_record.recall = metrics.get('recall', 0)
                model_record.f1_score = metrics.get('f1_score', 0)
                model_record.updated_at = datetime.utcnow()
            
            await session.commit()
            
            return {
                'status': 'success',
                'metrics': metrics,
                'timestamp': datetime.utcnow().isoformat()
            }
    
    return asyncio.run(_process())
