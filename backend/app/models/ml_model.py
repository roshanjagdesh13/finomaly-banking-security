"""
Machine Learning Model Management
Tracks ML models, training runs, and evaluations
"""
from sqlalchemy import ForeignKey, Column, String, Integer, DateTime, Text, Boolean, JSON, Numeric
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class MLModel(BaseModel):
    """
    ML Model registry
    Tracks trained machine learning models
    """
    __tablename__ = 'ml_models'
    
    # Model identification
    model_name = Column(String(100), nullable=False, index=True)
    model_type = Column(String(50), nullable=False)
    # Types: fraud_classifier, anomaly_detector, risk_scorer
    
    version = Column(String(50), nullable=False, index=True)
    
    # Model metadata
    algorithm = Column(String(100), nullable=False)
    # e.g., RandomForest, IsolationForest, LogisticRegression
    
    description = Column(Text, nullable=True)
    
    # Model status
    is_active = Column(Boolean, default=False, nullable=False)
    is_production = Column(Boolean, default=False, nullable=False)
    
    # Model artifacts
    artifact_path = Column(String(500), nullable=False)
    feature_names = Column(JSON, nullable=False)
    hyperparameters = Column(JSON, nullable=True)
    
    # Training information
    trained_at = Column(DateTime, nullable=False)
    trained_by = Column(Integer, nullable=True)
    training_duration_seconds = Column(Integer, nullable=True)
    
    # Dataset information
    training_dataset_size = Column(Integer, nullable=True)
    training_dataset_version = Column(String(50), nullable=True)
    training_dataset_hash = Column(String(64), nullable=True)
    
    # Performance metrics
    precision = Column(Numeric(5, 4), nullable=True)
    recall = Column(Numeric(5, 4), nullable=True)
    f1_score = Column(Numeric(5, 4), nullable=True)
    accuracy = Column(Numeric(5, 4), nullable=True)
    roc_auc = Column(Numeric(5, 4), nullable=True)
    pr_auc = Column(Numeric(5, 4), nullable=True)
    
    # Additional metrics
    additional_metrics = Column(JSON, nullable=True)
    confusion_matrix = Column(JSON, nullable=True)
    
    # Deployment information
    deployed_at = Column(DateTime, nullable=True)
    deployed_by = Column(Integer, nullable=True)
    deactivated_at = Column(DateTime, nullable=True)
    deactivation_reason = Column(Text, nullable=True)
    
    # Model monitoring
    prediction_count = Column(Integer, default=0, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    
    # Additional metadata
    metadata_json = Column("metadata", JSON, nullable=True)
    
    # Relationships
    evaluations = relationship(
        "MLModelEvaluation",
        back_populates="model",
        cascade="all, delete-orphan"
    )
    
    training_runs = relationship(
        "MLTrainingRun",
        back_populates="model",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<MLModel {self.model_name} v{self.version}>"
    
    @property
    def full_name(self) -> str:
        """Get full model identifier"""
        return f"{self.model_name}_v{self.version}"


class MLModelEvaluation(BaseModel):
    """
    ML Model evaluation records
    Tracks model performance on test/validation sets
    """
    __tablename__ = 'ml_model_evaluations'
    
    model_id = Column(
        Integer,
        ForeignKey('ml_models.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Evaluation details
    evaluation_type = Column(String(50), nullable=False)
    # Types: test, validation, cross_validation, production_monitoring
    
    dataset_name = Column(String(100), nullable=False)
    dataset_size = Column(Integer, nullable=False)
    
    # Performance metrics
    precision = Column(Numeric(5, 4), nullable=False)
    recall = Column(Numeric(5, 4), nullable=False)
    f1_score = Column(Numeric(5, 4), nullable=False)
    accuracy = Column(Numeric(5, 4), nullable=True)
    roc_auc = Column(Numeric(5, 4), nullable=True)
    pr_auc = Column(Numeric(5, 4), nullable=True)
    
    # Confusion matrix
    true_positives = Column(Integer, nullable=True)
    true_negatives = Column(Integer, nullable=True)
    false_positives = Column(Integer, nullable=True)
    false_negatives = Column(Integer, nullable=True)
    
    # Additional metrics
    additional_metrics = Column(JSON, nullable=True)
    
    # Evaluation metadata
    evaluated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    evaluated_by = Column(Integer, nullable=True)
    evaluation_duration_seconds = Column(Integer, nullable=True)
    
    # Results
    results = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Relationships
    model = relationship("MLModel", back_populates="evaluations")
    
    def __repr__(self) -> str:
        return f"<MLModelEvaluation model_id={self.model_id} f1={self.f1_score}>"


class MLTrainingRun(BaseModel):
    """
    ML Training run records
    Tracks individual training experiments
    """
    __tablename__ = 'ml_training_runs'
    
    model_id = Column(
        Integer,
        ForeignKey('ml_models.id', ondelete='CASCADE'),
        nullable=True,
        index=True
    )
    
    # Run identification
    run_name = Column(String(255), nullable=False)
    experiment_name = Column(String(100), nullable=True)
    
    # Training configuration
    algorithm = Column(String(100), nullable=False)
    hyperparameters = Column(JSON, nullable=False)
    
    # Dataset information
    training_dataset_path = Column(String(500), nullable=True)
    training_samples = Column(Integer, nullable=True)
    validation_samples = Column(Integer, nullable=True)
    test_samples = Column(Integer, nullable=True)
    
    # Training details
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Training status
    status = Column(String(50), default='running', nullable=False)
    # Status: running, completed, failed, cancelled
    
    # Training metrics (logged during training)
    training_metrics = Column(JSON, nullable=True)
    # Metrics by epoch/iteration
    
    # Final results
    final_train_score = Column(Numeric(5, 4), nullable=True)
    final_validation_score = Column(Numeric(5, 4), nullable=True)
    final_test_score = Column(Numeric(5, 4), nullable=True)
    
    # Performance
    best_epoch = Column(Integer, nullable=True)
    early_stopped = Column(Boolean, default=False, nullable=False)
    
    # Error information (if failed)
    error_message = Column(Text, nullable=True)
    error_traceback = Column(Text, nullable=True)
    
    # Artifacts
    artifact_path = Column(String(500), nullable=True)
    checkpoint_path = Column(String(500), nullable=True)
    
    # Run metadata
    git_commit = Column(String(40), nullable=True)
    environment_info = Column(JSON, nullable=True)
    tags = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Relationships
    model = relationship("MLModel", back_populates="training_runs")
    
    def __repr__(self) -> str:
        return f"<MLTrainingRun {self.run_name} status={self.status}>"
