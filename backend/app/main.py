"""
FastAPI Application Entry Point
Main application factory with middleware, routes, and lifecycle events
"""
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import init_db, close_db
from app.api.v1.api import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifecycle manager
    Handles startup and shutdown events
    """
    # Startup
    print(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"📊 Environment: {settings.ENVIRONMENT}")
    print(f"🔒 Debug Mode: {settings.DEBUG}")
    
    # Initialize database
    # await init_db()  # Uncomment when models are created
    
    yield
    
    # Shutdown
    print("🛑 Shutting down application...")
    await close_db()


# Create FastAPI application
app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION,
    docs_url="/docs" if settings.FEATURE_API_DOCS_ENABLED else None,
    redoc_url="/redoc" if settings.FEATURE_API_DOCS_ENABLED else None,
    openapi_url="/openapi.json" if settings.FEATURE_API_DOCS_ENABLED else None,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# Add GZip compression middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "status": "operational"
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    Used by Docker healthcheck and monitoring systems
    """
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }


@app.get("/health/detailed")
async def detailed_health_check():
    """
    Detailed health check for all system components
    Returns status for database, Redis, and application
    """
    from sqlalchemy import text
    from app.core.database import async_session_maker
    import redis.asyncio as aioredis
    
    health_status = {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.utcnow().isoformat(),
        "services": {}
    }
    
    # Check database
    try:
        async with async_session_maker() as session:
            result = await session.execute(text("SELECT 1"))
            result.scalar()
        health_status["services"]["database"] = {
            "status": "healthy",
            "message": "Connected"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["services"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Check Redis
    try:
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        await redis_client.ping()
        await redis_client.close()
        health_status["services"]["redis"] = {
            "status": "healthy",
            "message": "Connected"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["services"]["redis"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Check ML models availability
    try:
        from pathlib import Path
        ml_path = Path(settings.ML_MODEL_PATH)
        models_exist = ml_path.exists() and any(ml_path.glob("*.joblib"))
        
        health_status["services"]["ml_models"] = {
            "status": "healthy" if models_exist else "degraded",
            "message": "Models available" if models_exist else "No trained models found"
        }
    except Exception as e:
        health_status["services"]["ml_models"] = {
            "status": "degraded",
            "error": str(e)
        }
    
    return health_status


@app.get("/health/db")
async def database_health():
    """Database connectivity health check"""
    from sqlalchemy import text
    from app.core.database import async_session_maker
    
    try:
        async with async_session_maker() as session:
            # Execute simple query with timeout
            result = await session.execute(text("SELECT 1"))
            result.scalar()
        
        return {
            "status": "healthy",
            "service": "postgresql",
            "message": "Database connection successful"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "postgresql",
            "error": str(e)
        }


@app.get("/health/redis")
async def redis_health():
    """Redis connectivity health check"""
    import redis.asyncio as aioredis
    
    try:
        # Create Redis client
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        
        # Ping Redis
        await redis_client.ping()
        await redis_client.close()
        
        return {
            "status": "healthy",
            "service": "redis",
            "message": "Redis connection successful"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "redis",
            "error": str(e)
        }


# Include API routers
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Handle all uncaught exceptions"""
    # Log the exception
    print(f"❌ Unhandled exception: {exc}")
    
    # Don't expose internal errors in production
    if settings.is_production:
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred"}
        )
    
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)}
    )
