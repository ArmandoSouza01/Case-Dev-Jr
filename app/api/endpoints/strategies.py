"""
Strategy analysis endpoints.
"""
from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.services.strategy_service import StrategyService
from app.schemas.strategy_schemas import (
    StrategyAnalysisRequest, StrategySignalResponse, StrategyAnalysisResponse
)
from app.schemas.base import MessageResponse

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.post("/analyze", response_model=MessageResponse)
async def analyze_strategy(
    request: StrategyAnalysisRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_async_session)
):
    """Analyze a trading strategy."""
    strategy_service = StrategyService(session)
    
    try:
        # Start analysis in background
        background_tasks.add_task(
            _run_strategy_analysis,
            request.strategy_name,
            request.ticker,
            request.start_date,
            request.end_date,
            request.parameters,
            session
        )
        
        return MessageResponse(
            message=f"Strategy analysis started for {request.strategy_name} on {request.ticker}"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Strategy analysis failed: {str(e)}")


async def _run_strategy_analysis(
    strategy_name: str,
    ticker: str,
    start_date: str,
    end_date: str,
    parameters: dict,
    session: AsyncSession
):
    """Background task to run strategy analysis."""
    try:
        strategy_service = StrategyService(session)
        
        result = await strategy_service.analyze_strategy(
            strategy_name=strategy_name,
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            parameters=parameters
        )
        
        print(f"✅ Strategy analysis completed for {strategy_name} on {ticker}")
        print(f"📊 Signals generated: {len(result.get('signals', []))}")
        
    except Exception as e:
        print(f"❌ Error in strategy analysis: {e}")


@router.get("/signals/{ticker}", response_model=List[StrategySignalResponse])
async def get_strategy_signals(
    ticker: str,
    strategy: str = Query(..., description="Strategy name"),
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of signals"),
    session: AsyncSession = Depends(get_async_session)
):
    """Get strategy signals for a symbol."""
    strategy_service = StrategyService(session)
    
    try:
        signals = await strategy_service.get_strategy_signals(
            ticker=ticker,
            strategy_name=strategy,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        
        return signals
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get signals: {str(e)}")


@router.get("/available", response_model=List[dict])
async def get_available_strategies():
    """Get list of available strategies."""
    return [
        {
            "name": "sma_crossover",
            "description": "Simple Moving Average Crossover",
            "parameters": {
                "fast_period": {"type": "int", "default": 10, "min": 5, "max": 50},
                "slow_period": {"type": "int", "default": 20, "min": 10, "max": 200}
            }
        },
        {
            "name": "trend_following",
            "description": "Trend Following with ATR and Donchian",
            "parameters": {
                "atr_period": {"type": "int", "default": 14, "min": 5, "max": 50},
                "donchian_period": {"type": "int", "default": 20, "min": 10, "max": 100},
                "risk_per_trade": {"type": "float", "default": 0.01, "min": 0.001, "max": 0.1}
            }
        },
        {
            "name": "mean_reversion",
            "description": "Mean Reversion with RSI",
            "parameters": {
                "rsi_period": {"type": "int", "default": 14, "min": 5, "max": 50},
                "oversold_level": {"type": "int", "default": 30, "min": 10, "max": 40},
                "overbought_level": {"type": "int", "default": 70, "min": 60, "max": 90}
            }
        }
    ]


@router.get("/performance/{ticker}", response_model=dict)
async def get_strategy_performance(
    ticker: str,
    strategy: str = Query(..., description="Strategy name"),
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_async_session)
):
    """Get strategy performance metrics."""
    strategy_service = StrategyService(session)
    
    try:
        performance = await strategy_service.get_strategy_performance(
            ticker=ticker,
            strategy_name=strategy,
            start_date=start_date,
            end_date=end_date
        )
        
        return performance
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get performance: {str(e)}")


@router.post("/backtest", response_model=MessageResponse)
async def run_strategy_backtest(
    request: StrategyAnalysisRequest,
    background_tasks: BackgroundTasks,
    initial_cash: float = Query(100000.0, gt=0, description="Initial cash amount"),
    commission: float = Query(0.001, ge=0, le=0.1, description="Commission rate"),
    session: AsyncSession = Depends(get_async_session)
):
    """Run a strategy backtest."""
    strategy_service = StrategyService(session)
    
    try:
        # Start backtest in background
        background_tasks.add_task(
            _run_strategy_backtest,
            request.strategy_name,
            request.ticker,
            request.start_date,
            request.end_date,
            request.parameters,
            initial_cash,
            commission,
            session
        )
        
        return MessageResponse(
            message=f"Strategy backtest started for {request.strategy_name} on {request.ticker}"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Strategy backtest failed: {str(e)}")


async def _run_strategy_backtest(
    strategy_name: str,
    ticker: str,
    start_date: str,
    end_date: str,
    parameters: dict,
    initial_cash: float,
    commission: float,
    session: AsyncSession
):
    """Background task to run strategy backtest."""
    try:
        strategy_service = StrategyService(session)
        
        result = await strategy_service.run_strategy_backtest(
            strategy_name=strategy_name,
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            parameters=parameters,
            initial_cash=initial_cash,
            commission=commission
        )
        
        print(f"✅ Strategy backtest completed for {strategy_name} on {ticker}")
        print(f"📊 Final portfolio value: ${result.get('final_value', 0):,.2f}")
        
    except Exception as e:
        print(f"❌ Error in strategy backtest: {e}")


@router.get("/compare", response_model=dict)
async def compare_strategies(
    ticker: str = Query(..., description="Symbol to compare"),
    strategies: str = Query(..., description="Comma-separated strategy names"),
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_async_session)
):
    """Compare multiple strategies."""
    strategy_service = StrategyService(session)
    
    try:
        strategy_list = [s.strip() for s in strategies.split(",")]
        
        comparison = await strategy_service.compare_strategies(
            ticker=ticker,
            strategy_names=strategy_list,
            start_date=start_date,
            end_date=end_date
        )
        
        return comparison
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Strategy comparison failed: {str(e)}")


@router.get("/optimize/{ticker}", response_model=dict)
async def optimize_strategy(
    ticker: str,
    strategy: str = Query(..., description="Strategy name"),
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    metric: str = Query("sharpe_ratio", description="Optimization metric"),
    session: AsyncSession = Depends(get_async_session)
):
    """Optimize strategy parameters."""
    strategy_service = StrategyService(session)
    
    try:
        optimization_result = await strategy_service.optimize_strategy(
            ticker=ticker,
            strategy_name=strategy,
            start_date=start_date,
            end_date=end_date,
            optimization_metric=metric
        )
        
        return optimization_result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Strategy optimization failed: {str(e)}")
