"""
Job management endpoints.
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.services.base import JobService
from app.schemas.base import MessageResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/", response_model=List[dict])
async def list_jobs(
    status: Optional[str] = Query(None, description="Filter by job status"),
    job_type: Optional[str] = Query(None, description="Filter by job type"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    session: AsyncSession = Depends(get_async_session)
):
    """List all jobs with optional filtering."""
    job_service = JobService(session)
    
    try:
        filters = {}
        if status:
            filters['status'] = status
        if job_type:
            filters['job_type'] = job_type
        
        jobs = await job_service.list_jobs(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        return jobs
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list jobs: {str(e)}")


@router.get("/{job_id}", response_model=dict)
async def get_job(
    job_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Get a specific job by ID."""
    job_service = JobService(session)
    
    try:
        job = await job_service.get_job(job_id)
        
        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        return job
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get job: {str(e)}")


@router.get("/{job_id}/status", response_model=dict)
async def get_job_status(
    job_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Get job status and progress."""
    job_service = JobService(session)
    
    try:
        status = await job_service.get_job_status(job_id)
        
        if not status:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        return status
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get job status: {str(e)}")


@router.post("/{job_id}/cancel", response_model=MessageResponse)
async def cancel_job(
    job_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Cancel a running job."""
    job_service = JobService(session)
    
    try:
        success = await job_service.cancel_job(job_id)
        
        if not success:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found or cannot be cancelled")
        
        return MessageResponse(message=f"Job {job_id} cancelled successfully")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cancel job: {str(e)}")


@router.delete("/{job_id}", response_model=MessageResponse)
async def delete_job(
    job_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Delete a job record."""
    job_service = JobService(session)
    
    try:
        success = await job_service.delete_job(job_id)
        
        if not success:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        return MessageResponse(message=f"Job {job_id} deleted successfully")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete job: {str(e)}")


@router.get("/stats/summary", response_model=dict)
async def get_job_stats(
    session: AsyncSession = Depends(get_async_session)
):
    """Get job statistics summary."""
    job_service = JobService(session)
    
    try:
        stats = await job_service.get_job_stats()
        return stats
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get job stats: {str(e)}")


@router.get("/types/available", response_model=List[str])
async def get_available_job_types():
    """Get list of available job types."""
    return [
        "data_download",
        "indicator_calculation",
        "backtest_execution",
        "strategy_analysis",
        "ml_training",
        "ml_prediction",
        "data_cleanup",
        "report_generation"
    ]


@router.get("/status/available", response_model=List[str])
async def get_available_job_statuses():
    """Get list of available job statuses."""
    return [
        "pending",
        "running",
        "completed",
        "failed",
        "cancelled"
    ]


@router.post("/cleanup", response_model=MessageResponse)
async def cleanup_old_jobs(
    days_old: int = Query(30, ge=1, le=365, description="Delete jobs older than N days"),
    status_filter: Optional[str] = Query(None, description="Only delete jobs with this status"),
    session: AsyncSession = Depends(get_async_session)
):
    """Clean up old job records."""
    job_service = JobService(session)
    
    try:
        deleted_count = await job_service.cleanup_old_jobs(
            days_old=days_old,
            status_filter=status_filter
        )
        
        return MessageResponse(
            message=f"Cleaned up {deleted_count} old job records"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Job cleanup failed: {str(e)}")


@router.get("/running/count", response_model=dict)
async def get_running_jobs_count(
    session: AsyncSession = Depends(get_async_session)
):
    """Get count of currently running jobs."""
    job_service = JobService(session)
    
    try:
        count = await job_service.get_running_jobs_count()
        
        return {
            "running_jobs": count,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get running jobs count: {str(e)}")


@router.get("/failed/recent", response_model=List[dict])
async def get_recent_failed_jobs(
    hours: int = Query(24, ge=1, le=168, description="Look back N hours"),
    limit: int = Query(50, ge=1, le=200, description="Maximum number of jobs to return"),
    session: AsyncSession = Depends(get_async_session)
):
    """Get recent failed jobs."""
    job_service = JobService(session)
    
    try:
        failed_jobs = await job_service.get_recent_failed_jobs(
            hours=hours,
            limit=limit
        )
        
        return failed_jobs
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get failed jobs: {str(e)}")


@router.post("/{job_id}/retry", response_model=MessageResponse)
async def retry_job(
    job_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Retry a failed job."""
    job_service = JobService(session)
    
    try:
        success = await job_service.retry_job(job_id)
        
        if not success:
            raise HTTPException(
                status_code=404, 
                detail=f"Job {job_id} not found or cannot be retried"
            )
        
        return MessageResponse(message=f"Job {job_id} queued for retry")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retry job: {str(e)}")
