"""
Main FastAPI application module.
"""
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app
import structlog

from app.api.endpoints import backtests, data, health, symbols, jobs  # strategies, ml
from app.core.config import settings
from app.core.database import engine, create_tables
from app.utils.logging import setup_logging


# Setup structured logging
setup_logging()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.
    """
    logger.info("Starting Trading Backtest API", version=app.version)
    
    # Create database tables
    await create_tables()
    logger.info("Database tables created/verified")
    
    # Initialize services
    logger.info("Services initialized")
    
    yield
    
    # Cleanup
    logger.info("Shutting down Trading Backtest API")


# Create FastAPI application
app = FastAPI(
    title="Trading Backtest API",
    description="Advanced Trading Backtesting API with FastAPI and Backtrader",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.ENVIRONMENT == "development" else ["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.ENVIRONMENT == "development" else ["yourdomain.com", "*.yourdomain.com"],
)

# Add Prometheus metrics endpoint
if settings.ENABLE_METRICS:
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

# Include routers
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(symbols.router, prefix="/api/v1", tags=["symbols"])
app.include_router(data.router, prefix="/api/v1", tags=["data"])
# app.include_router(strategies.router, prefix="/api/v1", tags=["strategies"])
# app.include_router(ml.router, prefix="/api/v1", tags=["machine-learning"])
app.include_router(backtests.router, prefix="/api/v1", tags=["backtests"])
app.include_router(jobs.router, prefix="/api/v1", tags=["jobs"])


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler.
    """
    logger.error(
        "Unhandled exception",
        exc_info=exc,
        path=request.url.path,
        method=request.method,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {
        "status": "healthy",
        "version": app.version,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/")
async def root():
    """
    Root endpoint.
    """
    return {
        "message": "Trading Backtest API",
        "version": app.version,
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD,
        workers=settings.API_WORKERS if not settings.API_RELOAD else 1,
        log_level=settings.LOG_LEVEL.lower(),
    )
