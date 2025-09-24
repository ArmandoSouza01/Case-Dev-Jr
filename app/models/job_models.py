"""
Simplified job models following the original case schema.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, DateTime, Text, Integer, Boolean, Numeric, CheckConstraint
from app.models.base import BaseModel


class Job(BaseModel):
    """
    Main Job model for background task management.
    """

    __tablename__ = "jobs"

    name = Column(String(100), nullable=False, index=True, comment="Job name")
    type = Column(String(50), nullable=False, comment="Job type")
    status = Column(String(20), nullable=False, default="pending", comment="Job status")
    parameters = Column(Text, nullable=True, comment="Job parameters as JSON")
    result = Column(Text, nullable=True, comment="Job result as JSON")
    error_message = Column(Text, nullable=True, comment="Error message if failed")
    started_at = Column(DateTime(timezone=True), nullable=True, comment="When job started")
    finished_at = Column(DateTime(timezone=True), nullable=True, comment="When job finished")
    retry_count = Column(Integer, default=0, comment="Number of retries")
    max_retries = Column(Integer, default=3, comment="Maximum retries allowed")

    def __repr__(self) -> str:
        return f"<Job(name={self.name}, type={self.type}, status={self.status})>"


class JobRun(BaseModel):
    """
    Model for tracking job executions - simplified schema.
    job_runs(id, job_name, started_at, finished_at, status, message)
    """

    __tablename__ = "job_runs"

    job_name = Column(String(100), nullable=False, index=True, comment="Name of the job")
    started_at = Column(DateTime(timezone=True), nullable=True, comment="When job started")
    finished_at = Column(DateTime(timezone=True), nullable=True, comment="When job finished")
    status = Column(String(20), nullable=False, default="pending", comment="Job status")
    message = Column(Text, nullable=True, comment="Job message or error")

    def __repr__(self) -> str:
        return f"<JobRun(job_name={self.job_name}, status={self.status})>"
    
    def is_running(self) -> bool:
        """Check if the job is currently running."""
        return self.status == JobStatus.RUNNING
    
    def is_completed(self) -> bool:
        """Check if the job has completed successfully."""
        return self.status == JobStatus.COMPLETED
    
    def is_failed(self) -> bool:
        """Check if the job has failed."""
        return self.status == JobStatus.FAILED
    
    def can_retry(self) -> bool:
        """Check if the job can be retried."""
        return self.retry_count < self.max_retries and self.status in [JobStatus.FAILED, JobStatus.CANCELLED]
    
    def calculate_progress(self) -> Optional[float]:
        """Calculate progress percentage based on completed steps."""
        if self.total_steps and self.completed_steps is not None:
            return min(100.0, (self.completed_steps / self.total_steps) * 100.0)
        return self.progress_percentage
    
    def get_duration(self) -> Optional[float]:
        """Get job duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        elif self.execution_time_seconds:
            return float(self.execution_time_seconds)
        return None
    
    def is_overdue(self) -> bool:
        """Check if the job is overdue based on timeout."""
        if not self.timeout_seconds or not self.started_at or self.is_completed():
            return False
        
        elapsed = (datetime.utcnow() - self.started_at).total_seconds()
        return elapsed > self.timeout_seconds


class JobQueue(BaseModel):
    """
    Model for managing job queues and scheduling.
    """
    
    __tablename__ = "job_queues"
    
    # Queue information
    queue_name = Column(String(100), nullable=False, unique=True, index=True, comment="Name of the job queue")
    description = Column(Text, nullable=True, comment="Description of the queue")
    
    # Queue configuration
    max_concurrent_jobs = Column(Integer, nullable=False, default=5, comment="Maximum concurrent jobs in this queue")
    priority_weight = Column(Integer, nullable=False, default=1, comment="Priority weight for this queue")
    is_active = Column(Boolean, nullable=False, default=True, index=True, comment="Whether the queue is active")
    
    # Queue statistics
    total_jobs_processed = Column(Integer, nullable=False, default=0, comment="Total jobs processed by this queue")
    current_job_count = Column(Integer, nullable=False, default=0, comment="Current number of jobs in queue")
    average_execution_time = Column(
        Numeric(precision=10, scale=3),
        nullable=True,
        comment="Average execution time for jobs in this queue"
    )
    
    # Queue health
    last_job_at = Column(DateTime(timezone=True), nullable=True, comment="When the last job was processed")
    health_status = Column(String(50), nullable=False, default="healthy", comment="Health status of the queue")
    
    # Constraints
    __table_args__ = (
        CheckConstraint('max_concurrent_jobs > 0', name='ck_job_queue_max_concurrent_positive'),
        CheckConstraint('priority_weight > 0', name='ck_job_queue_priority_weight_positive'),
        CheckConstraint('total_jobs_processed >= 0', name='ck_job_queue_total_jobs_non_negative'),
        CheckConstraint('current_job_count >= 0', name='ck_job_queue_current_count_non_negative'),
        CheckConstraint(
            'average_execution_time IS NULL OR average_execution_time >= 0',
            name='ck_job_queue_avg_execution_time_non_negative'
        ),
    )
    
    def __repr__(self) -> str:
        return f"<JobQueue(name={self.queue_name}, active={self.is_active})>"
