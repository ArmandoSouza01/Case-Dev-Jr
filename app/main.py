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
            description=(
                    "<div style='font-family: Arial, Helvetica, sans-serif; line-height:1.4'>"
                    "<h1 style='font-size:1.6rem;margin-bottom:0.2rem'>🚀 API Avançada de Backtesting</h1>"
                    "<p style='color:#333;margin-top:0.2rem'>API REST para gerenciar símbolos e dados de mercado, executar backtests reprodutíveis e analisar resultados. Projetada para uso em pesquisa e produção.</p>"
                    "<hr style='border:none;height:1px;background:#eaeaea;margin:8px 0'/>"
                    "<h2 style='font-size:1.1rem;margin:8px 0'>🔍 Como funciona</h2>"
                    "<ul style='margin:6px 0 12px 20px;color:#222'>"
                    "<li><strong>📦 Symbols</strong> — cadastro e validação de instrumentos (ações, ETFs, futuros).</li>"
                    "<li><strong>📥 Ingestão</strong> — sincronização histórica (Yahoo), reamostragem e limpeza de gaps.</li>"
                    "<li><strong>📊 Indicadores</strong> — cálculo de SMA, EMA, RSI, Bollinger e outros.</li>"
                    "<li><strong>⚙️ Backtest</strong> — preparar dados → configurar estratégia → executar → coletar métricas.</li>"
                    "</ul>"
                    "<h2 style='font-size:1.1rem;margin:8px 0'>🔧 Componentes</h2>"
                    "<div style='display:flex;gap:12px;flex-wrap:wrap;margin-bottom:8px'>"
                    "<span style='background:#f4f6f8;padding:6px 8px;border-radius:6px'>API: FastAPI (/docs)</span>"
                    "<span style='background:#f4f6f8;padding:6px 8px;border-radius:6px'>Backtester: Backtrader</span>"
                    "<span style='background:#f4f6f8;padding:6px 8px;border-radius:6px'>Scheduler: jobs assíncronos</span>"
                    "</div>"
                    "<details style='margin-bottom:8px'><summary style='cursor:pointer'>💡 Exemplos rápidos</summary>"
                    "<div style='margin-top:8px'>"
                    "<div style='margin-bottom:6px'><strong>Criar símbolo</strong>: <code>POST /api/v1/symbols</code> — <code>{\"symbol\":\"AAPL\",\"exchange\":\"NASDAQ\",\"timezone\":\"US/Eastern\"}</code></div>"
                    "<div style='margin-bottom:6px'><strong>Sincronizar preços</strong>: <code>POST /api/v1/data/prices/sync</code> — <code>{\"symbol\":\"AAPL\",\"start\":\"2020-01-01\",\"end\":\"2024-12-31\"}</code></div>"
                    "<div style='margin-bottom:6px'><strong>Rodar backtest</strong>: <code>POST /api/v1/backtests/run</code> — <code>{\"strategy\":\"mean_reversion\",\"symbol\":\"AAPL\",\"cash\":10000}</code></div>"
                    "</div></details>"
                    "<h3 style='margin-top:4px'>📌 Boas práticas</h3>"
                    "<ul style='margin-left:20px'>"
                    "<li>Mantenha exchange/timezone corretos.</li>"
                    "<li>Defina custos e slippage para maior realismo.</li>"
                    "<li>Agende syncs regulares para manter dados atualizados.</li>"
                    "</ul>"
                    "<p style='color:#666;margin-top:6px'>Abra <code>/docs</code> para experimentar exemplos interativos. Em produção, habilite <code>/metrics</code>.</p>"
                    "</div>"
            ),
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
