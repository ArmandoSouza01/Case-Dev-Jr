"""
Base schemas with common configurations and mixins.
"""
from datetime import datetime
from typing import Optional, Generic, TypeVar, List, Any, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


# Type variable for generic pagination
T = TypeVar('T')


class SchemaBase(BaseModel):
    """
    Base schema with common configurations for all Pydantic models.
    """
    
    model_config = ConfigDict(
        # Use enum values instead of enum names
        use_enum_values=True,
        # Validate assignment when setting attributes
        validate_assignment=True,
        # Allow population by field name or alias
        populate_by_name=True,
        # Exclude None values from serialization
        exclude_none=True,
        # Use strict mode for better validation
        strict=False,
        # Allow extra fields (for flexibility)
        extra='forbid',
        # Validate default values
        validate_default=True,
        # Custom JSON schema configuration
        json_schema_extra={
            "examples": []
        }
    )


class IDMixin(SchemaBase):
    """
    Mixin for schemas that include an ID field.
    """
    
    # Allow string IDs too (tests may use non-UUID identifiers)
    id: Union[str, UUID] = Field(
        ...,
        description="Unique identifier (UUID or string)",
        examples=["123e4567-e89b-12d3-a456-426614174000", "backtest-id"]
    )


class DateTimeMixin(SchemaBase):
    """
    Mixin for schemas that include timestamp fields.
    """
    
    created_at: datetime = Field(
        ...,
        description="Creation timestamp",
        examples=["2024-01-15T10:30:00Z"]
    )
    
    updated_at: datetime = Field(
        ...,
        description="Last update timestamp", 
        examples=["2024-01-15T14:45:00Z"]
    )


class PaginationParams(SchemaBase):
    """
    Schema for pagination parameters.
    """
    
    page: int = Field(
        default=1,
        ge=1,
        description="Page number (1-based)",
        examples=[1, 2, 5]
    )
    
    size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Number of items per page (max 100)",
        examples=[10, 20, 50]
    )
    
    @field_validator('page')
    @classmethod
    def validate_page(cls, v: int) -> int:
        if v < 1:
            raise ValueError('Page must be greater than 0')
        return v
    
    @field_validator('size')
    @classmethod
    def validate_size(cls, v: int) -> int:
        if v < 1:
            raise ValueError('Size must be greater than 0')
        if v > 100:
            raise ValueError('Size cannot exceed 100')
        return v


class PaginationMeta(SchemaBase):
    """
    Schema for pagination metadata.
    """
    
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Items per page")
    total: int = Field(..., description="Total number of items")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")


class PaginatedResponse(SchemaBase, Generic[T]):
    """
    Generic schema for paginated responses.
    """
    
    data: List[T] = Field(..., description="List of items")
    meta: PaginationMeta = Field(..., description="Pagination metadata")
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "data": [],
                    "meta": {
                        "page": 1,
                        "size": 20,
                        "total": 100,
                        "pages": 5,
                        "hasNext": True,
                        "hasPrev": False
                    }
                }
            ]
        }
    )


class ErrorDetail(SchemaBase):
    """
    Schema for error details.
    """
    
    type: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    field: Optional[str] = Field(None, description="Field that caused the error")
    code: Optional[str] = Field(None, description="Error code")


class ErrorResponse(SchemaBase):
    """
    Schema for standardized error responses.
    """
    
    error: str = Field(..., description="Error summary")
    details: List[ErrorDetail] = Field(default_factory=list, description="Detailed error information")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    path: Optional[str] = Field(None, description="Request path that caused the error")
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "error": "Validation Error",
                    "details": [
                        {
                            "type": "value_error",
                            "message": "Ticker must be between 1 and 10 characters",
                            "field": "ticker",
                            "code": "invalid_length"
                        }
                    ],
                    "timestamp": "2024-01-15T10:30:00Z",
                    "path": "/api/v1/backtests"
                }
            ]
        }
    )


class SuccessResponse(SchemaBase):
    """
    Schema for simple success responses.
    """
    
    success: bool = Field(True, description="Operation success status")
    message: str = Field(..., description="Success message")
    data: Optional[Any] = Field(None, description="Optional response data")
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "success": True,
                    "message": "Operation completed successfully",
                    "data": None
                }
            ]
        }
    )


class MessageResponse(SchemaBase):
    """
    Schema for simple message responses.
    """
    
    message: str = Field(
        ...,
        description="Response message",
        examples=["Operation completed successfully", "Data updated"]
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": "Operation completed successfully"
                }
            ]
        }
    )


class HealthResponse(SchemaBase):
    """
    Schema for health check responses.
    """
    
    status: str = Field(..., description="Service status")
    service: str = Field(..., description="Service name")
    version: Optional[str] = Field(None, description="Service version")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Health check timestamp")
    database: Optional[str] = Field(None, description="Database status")
    
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "healthy",
                    "service": "Trading Backtest API",
                    "version": "1.0.0",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "database": "connected"
                }
            ]
        }
    )
