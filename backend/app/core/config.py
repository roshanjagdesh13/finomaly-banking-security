"""
Application Configuration
Centralized configuration management using Pydantic Settings
"""
from decimal import Decimal
from typing import Annotated, List, Optional
from pydantic import Field, field_validator, model_validator, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file="../.env",  # Load from project root
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application
    APP_NAME: str = "Finomaly"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Security
    SECRET_KEY: str = Field(..., min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Password Policy
    PASSWORD_MIN_LENGTH: int = 12
    PASSWORD_REQUIRE_UPPERCASE: bool = True
    PASSWORD_REQUIRE_LOWERCASE: bool = True
    PASSWORD_REQUIRE_DIGITS: bool = True
    PASSWORD_REQUIRE_SPECIAL: bool = True
    
    # Account Security
    MAX_LOGIN_ATTEMPTS: int = 5
    ACCOUNT_LOCKOUT_DURATION_MINUTES: int = 30
    SESSION_TIMEOUT_MINUTES: int = 60
    
    # Database
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./finomaly.db"
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_DEFAULT_TTL: int = 300
    CACHE_MAX_ENTRIES: int = 10000
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    CELERY_TASK_ALWAYS_EAGER: bool = False
    
    # Machine Learning
    ML_MODEL_PATH: str = "ml/artifacts"
    ML_ARTIFACT_VERSION: int | None = Field(default=None, ge=1)
    ML_MODELS_ENABLED: bool = True
    ML_MIN_TRAINING_SAMPLES: int = 1000
    ML_MODEL_CACHE_TTL: int = 3600
    
    # Feature Engineering
    FEATURE_LOOKBACK_DAYS: int = 90
    FEATURE_VELOCITY_WINDOW_MINUTES: int = 60
    FEATURE_TRANSACTION_HISTORY_LIMIT: int = 100
    
    # Model Performance Thresholds
    ML_MIN_PRECISION: float = 0.70
    ML_MIN_RECALL: float = 0.75
    ML_MIN_F1_SCORE: float = 0.72
    
    # Opt-in, single-currency monitoring policy for newly ingested transactions.
    REVIEW_AMOUNT_THRESHOLD: Annotated[Decimal, Field(gt=0, max_digits=15, decimal_places=2)] | None = None
    REVIEW_AMOUNT_CURRENCY: Annotated[str, Field(pattern=r"^[A-Z]{3}$")] | None = None

    @model_validator(mode="after")
    def validate_amount_policy(self):
        if (self.REVIEW_AMOUNT_THRESHOLD is None) != (self.REVIEW_AMOUNT_CURRENCY is None):
            raise ValueError("Set both REVIEW_AMOUNT_THRESHOLD and REVIEW_AMOUNT_CURRENCY, or neither")
        return self

    # Fraud Detection - Risk Scoring
    RISK_THRESHOLD_LOW: int = 25
    RISK_THRESHOLD_MODERATE: int = 50
    RISK_THRESHOLD_HIGH: int = 75
    RISK_THRESHOLD_CRITICAL: int = 90
    
    # Scoring Weights
    RISK_WEIGHT_ML_MODEL: float = 0.40
    RISK_WEIGHT_RULES: float = 0.30
    RISK_WEIGHT_BEHAVIOR: float = 0.20
    RISK_WEIGHT_VELOCITY: float = 0.10
    
    # Alert Configuration
    AUTO_ALERT_THRESHOLD: int = 50
    AUTO_ESCALATE_THRESHOLD: int = 85
    ALERT_RETENTION_DAYS: int = 365
    
    # Rule Engine
    RULES_ENGINE_ENABLED: bool = True
    RULES_CACHE_TTL: int = 300
    RULES_MAX_EXECUTION_TIME_SECONDS: int = 5
    
    # Behavioral Analysis
    BEHAVIOR_ANALYSIS_ENABLED: bool = True
    BEHAVIOR_MIN_HISTORY_DAYS: int = 7
    BEHAVIOR_ANOMALY_THRESHOLD: float = 2.5
    
    # API Configuration
    API_V1_PREFIX: str = "/api/v1"
    API_TITLE: str = "Finomaly API"
    API_DESCRIPTION: str = "AI-Powered Banking Fraud Detection System"
    API_VERSION: str = "1.0.0"
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000
    RATE_LIMIT_AUTH_PER_MINUTE: int = 10
    
    # Request Configuration
    MAX_REQUEST_SIZE_MB: int = 10
    REQUEST_TIMEOUT_SECONDS: int = 30
    UPLOAD_MAX_FILE_SIZE_MB: int = 5
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    # WebSocket
    WEBSOCKET_ENABLED: bool = True
    WEBSOCKET_HEARTBEAT_INTERVAL_SECONDS: int = 30
    WEBSOCKET_MAX_CONNECTIONS_PER_USER: int = 5
    WEBSOCKET_MESSAGE_QUEUE_SIZE: int = 1000
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_FILE_PATH: str = "logs/app.log"
    LOG_MAX_FILE_SIZE_MB: int = 100
    LOG_BACKUP_COUNT: int = 10
    
    # Audit Logging
    AUDIT_LOG_ENABLED: bool = True
    AUDIT_LOG_RETENTION_DAYS: int = 730
    
    # Email (Optional)
    EMAIL_ENABLED: bool = False
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: str = "noreply@finomaly.ai"
    SMTP_FROM_NAME: str = "Finomaly"
    SMTP_USE_TLS: bool = True
    
    # Notifications
    NOTIFICATION_ENABLED: bool = True
    NOTIFICATION_RETENTION_DAYS: int = 90
    
    # Synthetic Data (Development/Testing)
    SYNTHETIC_DATA_ENABLED: bool = True
    SYNTHETIC_CUSTOMER_COUNT: int = 500
    SYNTHETIC_TRANSACTION_RATE_PER_MINUTE: int = 10
    SYNTHETIC_FRAUD_RATE: float = 0.03
    SYNTHETIC_DATA_SEED: int = 42
    
    # Reporting
    REPORT_GENERATION_ENABLED: bool = True
    REPORT_MAX_ROWS: int = 50000
    REPORT_RETENTION_DAYS: int = 90
    
    # Monitoring & Health
    HEALTH_CHECK_ENABLED: bool = True
    HEALTH_CHECK_INTERVAL_SECONDS: int = 60
    DATABASE_HEALTH_CHECK_TIMEOUT_SECONDS: int = 5
    REDIS_HEALTH_CHECK_TIMEOUT_SECONDS: int = 3
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # Caching
    CACHE_ENABLED: bool = True
    
    # Background Processing
    ASYNC_PROCESSING_ENABLED: bool = True
    MAX_WORKER_THREADS: int = 4
    
    # Compliance
    DATA_RETENTION_DAYS: int = 2555
    MASK_SENSITIVE_DATA: bool = True
    ANONYMIZE_EXPORTS: bool = True
    
    # Feature Flags
    FEATURE_MFA_ENABLED: bool = False
    FEATURE_ADVANCED_ANALYTICS: bool = True
    FEATURE_EXPORT_ENABLED: bool = True
    FEATURE_API_DOCS_ENABLED: bool = True
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.ENVIRONMENT.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.ENVIRONMENT.lower() == "development"
    
    @property
    def is_testing(self) -> bool:
        """Check if running in test environment"""
        return self.ENVIRONMENT.lower() == "testing"


# Global settings instance
settings = Settings()
