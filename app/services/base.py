"""
Base classes and exceptions for services.
"""
import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List, TypeVar, Generic
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.database import get_async_session


# Type variables for generic repository
T = TypeVar('T')
CreateSchemaType = TypeVar('CreateSchemaType')
UpdateSchemaType = TypeVar('UpdateSchemaType')


class ServiceException(Exception):
    """
    Base exception for all service-related errors.
    """
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class DataServiceException(ServiceException):
    """Exception for data service operations."""
    pass


class BacktestServiceException(ServiceException):
    """Exception for backtest service operations."""
    pass


class StrategyServiceException(ServiceException):
    """Exception for strategy service operations."""
    pass


class MLServiceException(ServiceException):
    """Exception for ML service operations."""
    pass


class ValidationException(ServiceException):
    """Exception for validation errors."""
    pass


# Alias for backward compatibility
ValidationError = ValidationException


class NotFoundError(ServiceException):
    """Exception for resource not found errors."""
    pass


class DuplicateError(ServiceException):
    """Exception for duplicate resource errors."""
    pass


class ExternalAPIError(ServiceException):
    """Exception for external API errors."""
    pass


class BaseRepository(ABC, Generic[T]):
    """
    Abstract base repository for database operations.
    """
    
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    def get_model_class(self) -> type:
        """Return the SQLAlchemy model class."""
        pass
    
    async def get_by_id(self, id: UUID) -> Optional[T]:
        """Get entity by ID."""
        try:
            model_class = self.get_model_class()
            result = await self.db.get(model_class, id)
            return result
        except Exception as e:
            self.logger.error(f"Error getting {self.get_model_class().__name__} by ID {id}: {e}")
            raise ServiceException(f"Failed to get entity by ID: {e}")
    
    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[T]:
        """Get all entities with pagination and filters."""
        try:
            from sqlalchemy import select
            model_class = self.get_model_class()
            query = select(model_class)

            # Apply filters
            if filters:
                for key, value in filters.items():
                    if hasattr(model_class, key):
                        query = query.where(getattr(model_class, key) == value)

            # Apply pagination
            query = query.offset(skip).limit(limit)
            result = await self.db.execute(query)
            return result.scalars().all()
        except Exception as e:
            self.logger.error(f"Error getting all {self.get_model_class().__name__}: {e}")
            raise ServiceException(f"Failed to get entities: {e}")

    async def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count entities with optional filters."""
        try:
            from sqlalchemy import select, func
            model_class = self.get_model_class()
            query = select(func.count()).select_from(model_class)

            if filters:
                for key, value in filters.items():
                    if hasattr(model_class, key):
                        query = query.where(getattr(model_class, key) == value)

            result = await self.db.execute(query)
            return int(result.scalar() or 0)
        except Exception as e:
            self.logger.error(f"Error counting {self.get_model_class().__name__}: {e}")
            raise ServiceException(f"Failed to count entities: {e}")

    async def create(self, obj_in: CreateSchemaType) -> T:
        """Create new entity."""
        try:
            model_class = self.get_model_class()

            # Convert Pydantic model to dict
            if hasattr(obj_in, 'model_dump'):
                obj_data = obj_in.model_dump()
            elif hasattr(obj_in, 'dict'):
                obj_data = obj_in.dict()
            else:
                obj_data = dict(obj_in)

            db_obj = model_class(**obj_data)
            self.db.add(db_obj)
            await self.db.commit()
            await self.db.refresh(db_obj)
            return db_obj
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error creating {self.get_model_class().__name__}: {e}")
            raise ServiceException(f"Failed to create entity: {e}")

    async def update(self, id: UUID, obj_in: UpdateSchemaType) -> Optional[T]:
        """Update entity by ID."""
        try:
            db_obj = await self.get_by_id(id)
            if not db_obj:
                return None

            # Convert Pydantic model to dict
            if hasattr(obj_in, 'model_dump'):
                obj_data = obj_in.model_dump(exclude_unset=True)
            elif hasattr(obj_in, 'dict'):
                obj_data = obj_in.dict(exclude_unset=True)
            else:
                obj_data = dict(obj_in)

            for field, value in obj_data.items():
                setattr(db_obj, field, value)

            await self.db.commit()
            await self.db.refresh(db_obj)
            return db_obj
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error updating {self.get_model_class().__name__} {id}: {e}")
            raise ServiceException(f"Failed to update entity: {e}")

    async def delete(self, id: UUID) -> bool:
        """Delete entity by ID (soft delete if supported)."""
        try:
            db_obj = await self.get_by_id(id)
            if not db_obj:
                return False

            # Check if model supports soft delete
            if hasattr(db_obj, 'is_deleted'):
                db_obj.is_deleted = True
                await self.db.commit()
            else:
                await self.db.delete(db_obj)
                await self.db.commit()

            return True
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error deleting {self.get_model_class().__name__} {id}: {e}")
            raise ServiceException(f"Failed to delete entity: {e}")


class BaseService(ABC):
    """
    Abstract base service class with common functionality.
    """
    
    def __init__(self, db_session: Optional[AsyncSession] = None):
        self.db = db_session
        self.logger = logging.getLogger(self.__class__.__name__)
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup structured logging for the service."""
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def log_info(self, message: str, **kwargs):
        """Log info message with structured data."""
        extra_data = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        self.logger.info(f"{message} | {extra_data}" if extra_data else message)
    
    def log_error(self, message: str, error: Exception = None, **kwargs):
        """Log error message with structured data."""
        extra_data = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        error_msg = f" | Error: {str(error)}" if error else ""
        full_message = f"{message} | {extra_data}{error_msg}" if extra_data else f"{message}{error_msg}"
        self.logger.error(full_message)
    
    def log_warning(self, message: str, **kwargs):
        """Log warning message with structured data."""
        extra_data = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        self.logger.warning(f"{message} | {extra_data}" if extra_data else message)

    # Backwards-compatible underscored logging methods used in some modules/tests
    def _log_info(self, message: str, **kwargs):
        """Backward-compatible wrapper for log_info."""
        return self.log_info(message, **kwargs)

    def _log_error(self, message: str, error: Exception = None, **kwargs):
        """Backward-compatible wrapper for log_error."""
        return self.log_error(message, error=error, **kwargs)

    def _log_warning(self, message: str, **kwargs):
        """Backward-compatible wrapper for log_warning."""
        return self.log_warning(message, **kwargs)
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.db:
            await self.db.close()


class CacheService:
    """
    Simple in-memory cache service for optimization.
    """
    
    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        return self._cache.get(key)
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Set value in cache (TTL not implemented in simple version)."""
        self._cache[key] = value
        self.logger.debug(f"Cache set: {key}")
    
    def delete(self, key: str):
        """Delete value from cache."""
        if key in self._cache:
            del self._cache[key]
            self.logger.debug(f"Cache deleted: {key}")
    
    def clear(self):
        """Clear all cache."""
        self._cache.clear()
        self.logger.info("Cache cleared")
    
    def has(self, key: str) -> bool:
        """Check if key exists in cache."""
        return key in self._cache


# Global cache instance
cache_service = CacheService()


class ServiceRegistry:
    """
    Service registry for dependency injection.
    """
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
    
    def register(self, name: str, service: Any):
        """Register a service."""
        self._services[name] = service
    
    def get(self, name: str) -> Any:
        """Get a registered service."""
        if name not in self._services:
            raise ServiceException(f"Service '{name}' not registered")
        return self._services[name]
    
    def has(self, name: str) -> bool:
        """Check if service is registered."""
        return name in self._services


# Global service registry
service_registry = ServiceRegistry()


class JobService(BaseService):
    """
    Base service for background job management.
    """

    def __init__(self, db_session: Optional[Session] = None):
        super().__init__(db_session)
        self.job_queue = []

    async def create_job(self, job_type: str, parameters: Dict[str, Any]) -> str:
        """Create a new background job."""
        from datetime import datetime
        job_id = f"job_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        job = {
            "id": job_id,
            "type": job_type,
            "parameters": parameters,
            "status": "pending",
            "created_at": datetime.now().isoformat()
        }
        self.job_queue.append(job)
        self._log_info(f"Created job {job_id} of type {job_type}")
        return job_id

    async def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get job status."""
        for job in self.job_queue:
            if job["id"] == job_id:
                return job
        raise ServiceException(f"Job {job_id} not found")

    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a job."""
        for job in self.job_queue:
            if job["id"] == job_id:
                job["status"] = "cancelled"
                self._log_info(f"Cancelled job {job_id}")
                return True
        return False
