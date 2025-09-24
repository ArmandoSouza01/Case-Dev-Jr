"""
Job management endpoints.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.jobs.scheduler import job_scheduler
from app.schemas.base import SuccessResponse
from app.services.base import ServiceException
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/jobs")


@router.get("/scheduler/status")
async def get_scheduler_status():
    """
    Get job scheduler status and information.
    """
    try:
        status = await job_scheduler.get_job_status()
        return status
    except Exception as e:
        logger.error("Error getting scheduler status", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to get scheduler status")


@router.post("/scheduler/start", response_model=SuccessResponse)
async def start_scheduler():
    """
    Start the job scheduler.
    """
    try:
        await job_scheduler.start()
        return SuccessResponse(
            success=True,
            message="Job scheduler started successfully"
        )
    except Exception as e:
        logger.error("Error starting scheduler", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to start scheduler")


@router.post("/scheduler/stop", response_model=SuccessResponse)
async def stop_scheduler():
    """
    Stop the job scheduler.
    """
    try:
        await job_scheduler.stop()
        return SuccessResponse(
            success=True,
            message="Job scheduler stopped successfully"
        )
    except Exception as e:
        logger.error("Error stopping scheduler", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to stop scheduler")


@router.get("/scheduler/history")
async def get_job_history(
    job_id: Optional[str] = Query(None, description="Specific job ID to get history for"),
    limit: int = Query(50, ge=1, le=200, description="Maximum number of records")
):
    """
    Get job execution history.
    """
    try:
        history = await job_scheduler.get_job_history(job_id, limit)
        return history
    except Exception as e:
        logger.error("Error getting job history", error=e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to get job history")


@router.post("/scheduler/run/{job_id}", response_model=SuccessResponse)
async def run_job_manually(job_id: str):
    """
    Manually trigger a scheduled job.

    Available job IDs:
    - daily_indicators: Update OHLCV and recalculate indicators
    - health_check: Check system health
    - market_hours_sync: Sync data during market hours
    - weekly_cleanup: Clean up old data
    """
    try:
        result = await job_scheduler.run_job_now(job_id)
        return SuccessResponse(
            success=True,
            message=result['message'],
            data=result
        )
    except ServiceException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Error running job manually", error=e, job_id=job_id)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                          detail="Failed to run job")


@router.get("/available")
async def get_available_jobs():
    """
    Get list of available scheduled jobs.
    """
    return {
        "scheduled_jobs": [
            {
                "id": "daily_indicators",
                "name": "Daily Indicators Update",
                "description": "Update OHLCV data and recalculate indicators for all symbols",
                "schedule": "Daily at 21:30 BRT",
                "can_run_manually": True
            },
            {
                "id": "health_check",
                "name": "System Health Check",
                "description": "Check database and Yahoo Finance connectivity",
                "schedule": "Every 15 minutes",
                "can_run_manually": True
            },
            {
                "id": "market_hours_sync",
                "name": "Market Hours Data Sync",
                "description": "Sync data for common symbols during market hours",
                "schedule": "Hourly 9-17 BRT",
                "can_run_manually": True
            },
            {
                "id": "weekly_cleanup",
                "name": "Weekly Data Cleanup",
                "description": "Clean up old job history and temporary data",
                "schedule": "Sunday at 2 AM",
                "can_run_manually": True
            }
        ],
        "notes": [
            "Jobs follow the case requirements for daily indicators at 21:30 BRT",
            "Health checks monitor Postgres and Yahoo Finance latency",
            "All jobs can be triggered manually via the run endpoint"
        ]
    }
