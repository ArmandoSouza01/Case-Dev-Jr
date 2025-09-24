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

from app.api.endpoints import backtests, data, health, symbols, jobs, strategies, ml
from app.core.config import settings
from app.core.database import engine, create_tables
from app.jobs.scheduler import job_scheduler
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
    
    # Start background job scheduler
    await job_scheduler.start()
    logger.info("Background job scheduler started")
    
    # Initialize services
    logger.info("Services initialized")
    
    yield
    
    # Cleanup
    await job_scheduler.stop()
    logger.info("Background job scheduler stopped")
    logger.info("Shutting down Trading Backtest API")


# Create FastAPI application
app = FastAPI(
    title="Trading Backtest API",
    description="""
    ## Advanced Trading Backtesting API with FastAPI and Backtrader

    This API provides comprehensive functionality for backtesting trading strategies, managing financial data, and analyzing performance metrics.

    ### Key Features:
    * **Symbol Management**: Create, update, and manage financial symbols (stocks, ETFs, etc.)
    * **Data Management**: Sync price data from Yahoo Finance and calculate technical indicators
    * **Backtesting Engine**: Run backtests using various trading strategies (trend following, mean reversion, etc.)
    * **Job Scheduling**: Automated data updates and system maintenance tasks
    * **Data Quality**: Comprehensive data quality analysis and statistics

    ### API Organization:
    * **Health**: System health and status monitoring endpoints
    * **Symbols**: Financial symbol management and validation
    * **Data**: Price data synchronization, indicators, and quality metrics
    * **Backtests**: Trading strategy backtesting and results analysis
    * **Jobs**: Background job management and scheduling

    ### Getting Started:
    1. Use `/api/v1/symbols/` to manage financial symbols
    2. Use `/api/v1/data/prices/sync` to synchronize price data
    3. Use `/api/v1/backtests/run` to execute trading strategies
    4. Use `/api/v1/backtests/{id}/results` to analyze performance
    """,
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
    contact={
        "name": "Trading Backtest API Support",
        "url": "https://github.com/yourrepo/trading-backtest-api",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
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
app.include_router(
    health.router,
    prefix="/api/v1",
    tags=["🏥 Health"],
    responses={404: {"description": "Not found"}}
)
app.include_router(
    symbols.router,
    prefix="/api/v1",
    tags=["📊 Symbols"],
    responses={404: {"description": "Symbol not found"}}
)
app.include_router(
    data.router,
    prefix="/api/v1",
    tags=["💾 Data Management"],
    responses={404: {"description": "Data not found"}}
)
app.include_router(
    strategies.router,
    prefix="/api/v1",
    tags=["🎯 Strategies"],
    responses={404: {"description": "Strategy not found"}}
)
app.include_router(
    ml.router,
    prefix="/api/v1",
    tags=["🧠 Machine Learning"],
    responses={404: {"description": "ML model not found"}}
)
app.include_router(
    backtests.router,
    prefix="/api/v1",
    tags=["🔄 Backtests"],
    responses={404: {"description": "Backtest not found"}}
)
app.include_router(
    jobs.router,
    prefix="/api/v1",
    tags=["⚙️ Jobs & Scheduling"],
    responses={404: {"description": "Job not found"}}
)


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


@app.get("/health", tags=["🏥 Health"], summary="Quick Health Check",
         description="Simple health check endpoint for load balancers and monitoring systems.")
async def health_check():
    """
    Quick health check endpoint for external monitoring.

    Returns basic system status information including version and environment.
    This endpoint is optimized for frequent calls from load balancers and monitoring tools.
    """
    return {
        "status": "healthy",
        "version": app.version,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/", tags=["📋 Info"], summary="API Information",
         description="Root endpoint providing API overview and navigation links.")
async def root():
    """
    API root endpoint providing basic information and navigation.

    Returns:
    - API name and version
    - Links to documentation
    - Quick health check endpoint
    - Environment information

    This is typically the first endpoint users visit to understand the API structure.
    """
    return {
        "message": "Trading Backtest API",
        "version": app.version,
        "docs": "/docs",
        "health": "/health",
        "api_base": "/api/v1",
        "environment": settings.ENVIRONMENT,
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
