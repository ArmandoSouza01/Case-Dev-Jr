"""
Backtest API endpoints.
"""
import asyncio
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.schemas.backtest_schemas import (
    BacktestCreate, BacktestResponse, BacktestStatus, BacktestListResponse,
    BacktestSummary, BacktestRunRequest
)
from app.schemas.base import SuccessResponse, ErrorResponse, PaginationParams
from app.services.backtest_service import BacktestManager
from app.core.database import AsyncSessionLocal
from app.services.base import NotFoundError, BacktestServiceException
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/backtests")


@router.post("/", response_model=BacktestResponse, status_code=status.HTTP_201_CREATED)
async def create_backtest(
    backtest_data: BacktestCreate,
    db: AsyncSession = Depends(get_async_session),
):
    """Create a backtest without running it."""
    try:
        # Use app's AsyncSessionLocal to avoid cross-event-loop AsyncSession problems
        async with AsyncSessionLocal() as session:
            manager = BacktestManager(session)
            backtest = await manager.create_backtest(backtest_data)
            return backtest
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except BacktestServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Unexpected error in create_backtest", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.post("/run", response_model=BacktestResponse, status_code=status.HTTP_201_CREATED)
async def run_backtest(
    backtest_data: BacktestCreate,
    background_tasks: BackgroundTasks,
    async_execution: bool = Query(True, description="Run backtest asynchronously"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Create and run a new backtest.

    This is the main endpoint from the case requirements:
    POST /backtests/run - Dispara um backtest
    """
    try:
        logger.info("Creating and running backtest", ticker=backtest_data.ticker)

        # Use a fresh application session for request handling to avoid cross-loop issues
        async with AsyncSessionLocal() as session:
            backtest_manager = BacktestManager(session)

            # Create backtest
            backtest = await backtest_manager.create_backtest(backtest_data)

            if async_execution:
                # Schedule background runner using asyncio task
                async def _run_bg_async(bid: str):
                    try:
                        logger.info("Starting background backtest execution", backtest_id=bid)
                        # Create completely new session for background task
                        from app.core.database import engine
                        from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

                        # Create isolated session maker
                        BackgroundSessionLocal = async_sessionmaker(
                            engine,
                            class_=AsyncSession,
                            expire_on_commit=False,
                        )

                        async with BackgroundSessionLocal() as bg_session:
                            mgr = BacktestManager(bg_session)
                            await mgr.run_backtest_async(bid)
                            logger.info("Background backtest completed successfully", backtest_id=bid)

                    except Exception as e:
                        logger.error("Backtest execution failed", error=e, backtest_id=bid)
                        # Update backtest status to failed
                        try:
                            BackgroundSessionLocal = async_sessionmaker(
                                engine,
                                class_=AsyncSession,
                                expire_on_commit=False,
                            )
                            async with BackgroundSessionLocal() as error_session:
                                error_mgr = BacktestManager(error_session)
                                await error_mgr.backtest_repo.update(bid, {
                                    'status': 'failed',
                                    'error_message': str(e)
                                })
                        except Exception as update_error:
                            logger.error("Failed to update backtest status", error=update_error, backtest_id=bid)

                background_tasks.add_task(_run_bg_async, str(backtest.id))
                logger.info("Backtest scheduled for async execution", backtest_id=backtest.id)
                return backtest
            else:
                # Run synchronously within the same session
                result = await backtest_manager.run_backtest_async(str(backtest.id))
                logger.info("Backtest completed synchronously", backtest_id=backtest.id)
                return result

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except BacktestServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Unexpected error in run_backtest", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Internal server error")


@router.get("/", response_model=BacktestListResponse)
async def list_backtests(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    status_filter: Optional[BacktestStatus] = Query(None, description="Filter by status"),
    ticker_filter: Optional[str] = Query(None, description="Filter by ticker"),
    strategy_filter: Optional[str] = Query(None, description="Filter by strategy type"),
    db: AsyncSession = Depends(get_async_session),
):
    """
    List all backtests with pagination and filtering.

    From case requirements:
    GET /backtests - Lista backtests com paginação e filtros
    """
    try:
        logger.info("Listing backtests",
                   page=page, size=size,
                   status_filter=status_filter,
                   ticker_filter=ticker_filter)

        # Open a fresh session from the app's AsyncSessionLocal to avoid cross-loop sessions
        async with AsyncSessionLocal() as session:
            backtest_manager = BacktestManager(session)

            # Convert to skip/limit
            skip = (page - 1) * size

            # Get backtests (simplified - would implement filtering in repository)
            backtests = await backtest_manager.backtest_repo.get_all(
                skip=skip, limit=size
            )

            # Convert to summary format
            backtest_summaries = []
            for bt in backtests:
                summary = BacktestSummary(
                    id=bt.id,
                    created_at=bt.created_at,
                    updated_at=bt.updated_at,
                    ticker=bt.ticker,
                    start_date=bt.start_date.date() if hasattr(bt.start_date, 'date') else bt.start_date,
                    end_date=bt.end_date.date() if hasattr(bt.end_date, 'date') else bt.end_date,
                    strategy_type=bt.strategy_type,
                    initial_cash=float(bt.initial_cash),
                    commission=float(bt.commission),
                    status=bt.status
                )
                backtest_summaries.append(summary)

            # Get total count (simplified)
            total = len(backtests)  # Would implement proper count in repository

            # Pagination metadata
            pagination_meta = {
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size,
                "has_next": page * size < total,
                "has_prev": page > 1
            }

            return BacktestListResponse(
                data=backtest_summaries,
                meta=pagination_meta
            )

    except Exception as e:
        logger.error("Error listing backtests", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to list backtests")


@router.get("/{backtest_id}/results", response_model=BacktestResponse)
async def get_backtest_results(
    backtest_id: UUID,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get complete backtest results.

    From case requirements:
    GET /backtests/{id}/results - Retorna resultados e séries
    """
    try:
        logger.info("Getting backtest results", backtest_id=str(backtest_id))

        backtest_manager = BacktestManager(db)
        result = await backtest_manager.get_backtest_results(str(backtest_id))

        return result

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except BacktestServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Error getting backtest results", error=e, backtest_id=str(backtest_id))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to get backtest results")


@router.put("/{backtest_id}", response_model=BacktestResponse)
async def update_backtest(
    backtest_id: UUID,
    update_data: dict,
    db: AsyncSession = Depends(get_async_session),
):
    """Update a backtest (e.g., initial_cash, commission, strategy_params)."""
    try:
        manager = BacktestManager(db)
        updated = await manager.backtest_repo.update(str(backtest_id), update_data)
        if not updated:
            raise NotFoundError(f"Backtest {backtest_id} not found")
        return manager._backtest_to_response(updated)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error("Error updating backtest", error=e, backtest_id=str(backtest_id))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to update backtest")

@router.get("/{backtest_id}", response_model=BacktestResponse)
async def get_backtest(
    backtest_id: UUID,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get a specific backtest by ID.
    """
    try:
        logger.info("Getting backtest", backtest_id=str(backtest_id))

        backtest_manager = BacktestManager(db)
        backtest = await backtest_manager.get_backtest_results(str(backtest_id))

        return backtest

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error("Error getting backtest", error=e, backtest_id=str(backtest_id))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to get backtest")


@router.post("/{backtest_id}/run", response_model=BacktestResponse)
async def run_existing_backtest(
    backtest_id: UUID,
    run_request: BacktestRunRequest = BacktestRunRequest(),
    background_tasks: BackgroundTasks = None,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Run an existing backtest.
    """
    try:
        logger.info("Running existing backtest", backtest_id=str(backtest_id))

        backtest_manager = BacktestManager(db)

        if run_request.async_execution and background_tasks:
            # Get current backtest to return
            backtest = await backtest_manager.backtest_repo.get_by_id(str(backtest_id))
            if not backtest:
                raise NotFoundError(f"Backtest {backtest_id} not found")

            # Update status to pending and run in background
            await backtest_manager.backtest_repo.update(str(backtest_id), {'status': BacktestStatus.PENDING})
            background_tasks.add_task(backtest_manager.run_backtest_async, str(backtest_id))

            # Convert SQLAlchemy model to response schema
            return backtest_manager._backtest_to_response(backtest)
        else:
            # Run synchronously
            result = await backtest_manager.run_backtest_async(str(backtest_id))
            return result

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except BacktestServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Error running backtest", error=e, backtest_id=str(backtest_id))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to run backtest")


@router.delete("/{backtest_id}", response_model=SuccessResponse)
async def delete_backtest(
    backtest_id: UUID,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Delete a backtest and all associated data.
    """
    try:
        logger.info("Deleting backtest", backtest_id=str(backtest_id))

        backtest_manager = BacktestManager(db)

        # Check if backtest exists
        backtest = await backtest_manager.backtest_repo.get_by_id(str(backtest_id))
        if not backtest:
            raise NotFoundError(f"Backtest {backtest_id} not found")

        # Delete backtest (cascade will handle related records)
        await backtest_manager.backtest_repo.delete(str(backtest_id))

        return SuccessResponse(
            success=True,
            message=f"Backtest {backtest_id} deleted successfully"
        )

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error("Error deleting backtest", error=e, backtest_id=str(backtest_id))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to delete backtest")


@router.get("/{backtest_id}/trades")
async def get_backtest_trades(
    backtest_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get trades from a backtest with pagination.
    """
    try:
        logger.info("Getting backtest trades", backtest_id=str(backtest_id))

        backtest_manager = BacktestManager(db)

        # Check if backtest exists
        backtest = await backtest_manager.backtest_repo.get_by_id(str(backtest_id))
        if not backtest:
            raise NotFoundError(f"Backtest {backtest_id} not found")

        # Get trades
        trades = await backtest_manager.trade_repo.get_trades_by_backtest(str(backtest_id))

        # Apply pagination
        paginated_trades = trades[skip:skip + limit]

        # Convert to response format
        trade_results = []
        for trade in paginated_trades:
            trade_results.append({
                "date": trade.date,
                "side": trade.side,
                "price": float(trade.price),
                "size": trade.size,
                "commission": float(trade.commission),
                "pnl": float(trade.pnl) if trade.pnl else None
            })

        return {
            "trades": trade_results,
            "total": len(trades),
            "skip": skip,
            "limit": limit
        }

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error("Error getting trades", error=e, backtest_id=str(backtest_id))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to get trades")


@router.get("/{backtest_id}/metrics")
async def get_backtest_metrics(
    backtest_id: UUID,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Get backtest performance metrics.
    """
    try:
        logger.info("Getting backtest metrics", backtest_id=str(backtest_id))

        backtest_manager = BacktestManager(db)

        # Get metrics
        metrics = await backtest_manager.metric_repo.get_metrics_by_backtest(str(backtest_id))
        if not metrics:
            raise NotFoundError(f"No metrics found for backtest {backtest_id}")

        return {
            "backtest_id": backtest_id,
            "total_return": float(metrics.total_return),
            "sharpe_ratio": float(metrics.sharpe),
            "max_drawdown": float(metrics.max_drawdown),
            "win_rate": float(metrics.win_rate),
            "avg_trade_return": float(metrics.avg_trade_return),
            "total_trades": metrics.total_trades,
            "winning_trades": metrics.winning_trades,
            "losing_trades": metrics.losing_trades
        }

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error("Error getting metrics", error=e, backtest_id=str(backtest_id))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to get metrics")
