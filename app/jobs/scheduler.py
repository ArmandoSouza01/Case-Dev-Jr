"""
Job scheduler for background tasks.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from concurrent.futures import ThreadPoolExecutor

from app.core.database import get_async_session
from app.services.base import JobService
from app.jobs.data_jobs import data_job_manager
from app.jobs.backtest_jobs import backtest_job_manager
import structlog

logger = structlog.get_logger(__name__)


class JobScheduler:
    """Simple job scheduler for background tasks."""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.running_jobs = {}
        self.job_queue = asyncio.Queue()
        self.is_running = False
    
    async def start(self):
        """Start the job scheduler."""
        if self.is_running:
            return
        
        self.is_running = True
        logger.info("Starting job scheduler", max_workers=self.max_workers)
        
        # Start worker tasks
        for i in range(self.max_workers):
            asyncio.create_task(self._worker(f"worker-{i}"))
        
        # Start job monitor
        asyncio.create_task(self._monitor_jobs())
    
    async def stop(self):
        """Stop the job scheduler."""
        self.is_running = False
        logger.info("Stopping job scheduler")
        
        # Cancel running jobs
        for job_id, task in self.running_jobs.items():
            if not task.done():
                task.cancel()
                logger.info(f"Cancelled job", job_id=job_id)
        
        self.executor.shutdown(wait=True)
    
    async def _worker(self, worker_name: str):
        """Worker task to process jobs from queue."""
        logger.info(f"Starting worker", worker=worker_name)
        
        while self.is_running:
            try:
                # Get job from queue with timeout
                job_data = await asyncio.wait_for(
                    self.job_queue.get(),
                    timeout=1.0
                )
                
                job_id = job_data["job_id"]
                job_type = job_data["job_type"]
                
                logger.info(
                    f"Worker processing job",
                    worker=worker_name,
                    job_id=job_id,
                    job_type=job_type
                )
                
                # Execute job
                task = asyncio.create_task(self._execute_job(job_data))
                self.running_jobs[job_id] = task
                
                try:
                    await task
                except Exception as e:
                    logger.error(
                        f"Job execution failed",
                        worker=worker_name,
                        job_id=job_id,
                        error=str(e)
                    )
                finally:
                    # Remove from running jobs
                    if job_id in self.running_jobs:
                        del self.running_jobs[job_id]
                
                # Mark task as done
                self.job_queue.task_done()
                
            except asyncio.TimeoutError:
                # No job available, continue
                continue
            except Exception as e:
                logger.error(f"Worker error", worker=worker_name, error=str(e))
                await asyncio.sleep(1)
        
        logger.info(f"Worker stopped", worker=worker_name)
    
    async def _execute_job(self, job_data: Dict[str, Any]):
        """Execute a specific job based on its type."""
        job_id = job_data["job_id"]
        job_type = job_data["job_type"]
        params = job_data["parameters"]
        
        try:
            if job_type == "data_download":
                await data_job_manager.download_data_job(
                    job_id=job_id,
                    ticker=params["ticker"],
                    start_date=params["start_date"],
                    end_date=params["end_date"]
                )
            
            elif job_type == "indicator_calculation":
                await data_job_manager.calculate_indicators_job(
                    job_id=job_id,
                    ticker=params["ticker"],
                    indicators=params["indicators"],
                    start_date=params["start_date"],
                    end_date=params["end_date"]
                )
            
            elif job_type == "data_sync":
                await data_job_manager.sync_data_job(
                    job_id=job_id,
                    tickers=params["tickers"],
                    days_back=params.get("days_back", 30)
                )
            
            elif job_type == "data_cleanup":
                await data_job_manager.cleanup_old_data_job(
                    job_id=job_id,
                    days_to_keep=params.get("days_to_keep", 365)
                )
            
            elif job_type == "backtest_execution":
                await backtest_job_manager.run_backtest_job(
                    job_id=job_id,
                    ticker=params["ticker"],
                    strategy_name=params["strategy_name"],
                    start_date=params["start_date"],
                    end_date=params["end_date"],
                    initial_cash=params["initial_cash"],
                    commission=params["commission"],
                    parameters=params["strategy_parameters"]
                )
            
            elif job_type == "strategy_analysis":
                await backtest_job_manager.strategy_analysis_job(
                    job_id=job_id,
                    ticker=params["ticker"],
                    strategy_name=params["strategy_name"],
                    start_date=params["start_date"],
                    end_date=params["end_date"],
                    parameters=params["strategy_parameters"]
                )
            
            elif job_type == "ml_training":
                await backtest_job_manager.ml_training_job(
                    job_id=job_id,
                    ticker=params["ticker"],
                    model_type=params["model_type"],
                    features=params["features"],
                    train_start=params["train_start"],
                    train_end=params["train_end"],
                    test_start=params.get("test_start"),
                    test_end=params.get("test_end")
                )
            
            elif job_type == "batch_backtest":
                await backtest_job_manager.batch_backtest_job(
                    job_id=job_id,
                    tickers=params["tickers"],
                    strategy_name=params["strategy_name"],
                    start_date=params["start_date"],
                    end_date=params["end_date"],
                    initial_cash=params["initial_cash"],
                    commission=params["commission"],
                    parameters=params["strategy_parameters"]
                )
            
            else:
                raise ValueError(f"Unknown job type: {job_type}")
        
        except Exception as e:
            logger.error(f"Job execution failed", job_id=job_id, job_type=job_type, error=str(e))
            raise
    
    async def _monitor_jobs(self):
        """Monitor running jobs and handle timeouts."""
        while self.is_running:
            try:
                async with get_async_session() as session:
                    job_service = JobService(session)
                    
                    # Check for stuck jobs (running for more than 1 hour)
                    stuck_jobs = await job_service.get_stuck_jobs(hours=1)
                    
                    for job in stuck_jobs:
                        job_id = job["id"]
                        
                        # Cancel if running locally
                        if job_id in self.running_jobs:
                            task = self.running_jobs[job_id]
                            if not task.done():
                                task.cancel()
                                logger.warning(f"Cancelled stuck job", job_id=job_id)
                        
                        # Mark as failed in database
                        await job_service.fail_job(
                            job_id,
                            "Job timed out after 1 hour"
                        )
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                logger.error(f"Job monitor error", error=str(e))
                await asyncio.sleep(60)
    
    async def schedule_job(
        self,
        job_type: str,
        parameters: Dict[str, Any],
        priority: int = 0,
        delay_seconds: int = 0
    ) -> int:
        """Schedule a new job."""
        async with get_async_session() as session:
            job_service = JobService(session)
            
            # Create job record
            job_data = {
                "job_type": job_type,
                "status": "pending",
                "parameters": parameters,
                "priority": priority,
                "scheduled_at": datetime.utcnow() + timedelta(seconds=delay_seconds)
            }
            
            job = await job_service.create_job(job_data)
            
            # Add to queue
            queue_data = {
                "job_id": job.id,
                "job_type": job_type,
                "parameters": parameters,
                "priority": priority
            }
            
            if delay_seconds > 0:
                # Schedule for later
                asyncio.create_task(self._delayed_schedule(queue_data, delay_seconds))
            else:
                # Add immediately
                await self.job_queue.put(queue_data)
            
            logger.info(
                f"Job scheduled",
                job_id=job.id,
                job_type=job_type,
                delay_seconds=delay_seconds
            )
            
            return job.id
    
    async def _delayed_schedule(self, job_data: Dict[str, Any], delay_seconds: int):
        """Schedule a job with delay."""
        await asyncio.sleep(delay_seconds)
        await self.job_queue.put(job_data)
        
        logger.info(
            f"Delayed job added to queue",
            job_id=job_data["job_id"],
            job_type=job_data["job_type"]
        )
    
    def get_status(self) -> Dict[str, Any]:
        """Get scheduler status."""
        return {
            "is_running": self.is_running,
            "max_workers": self.max_workers,
            "running_jobs": len(self.running_jobs),
            "queue_size": self.job_queue.qsize(),
            "running_job_ids": list(self.running_jobs.keys())
        }


# Global scheduler instance
job_scheduler = JobScheduler()
