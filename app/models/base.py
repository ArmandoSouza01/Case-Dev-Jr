"""
Base models and mixins for SQLAlchemy.
"""
import uuid
from datetime import datetime
from typing import Any, Dict

from sqlalchemy import Column, DateTime, String, Boolean, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import declarative_base

# Create the base class
Base = declarative_base()


class TimestampMixin:
    """
    Mixin that adds timestamp fields to models.
    """
    
    @declared_attr
    def created_at(cls):
        return Column(
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
            index=True,
        )
    
    @declared_attr
    def updated_at(cls):
        return Column(
            DateTime(timezone=True),
            server_default=func.now(),
            onupdate=func.now(),
            nullable=False,
            index=True,
        )


class UUIDMixin:
    """
    Mixin that adds UUID primary key to models.
    """
    
    @declared_attr
    def id(cls):
        return Column(
            UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            unique=True,
            nullable=False,
        )


class SoftDeleteMixin:
    """
    Mixin that adds soft delete functionality.
    """
    
    @declared_attr
    def deleted_at(cls):
        return Column(DateTime(timezone=True), nullable=True, index=True)
    
    @declared_attr
    def is_deleted(cls):
        return Column(Boolean, default=False, nullable=False, index=True)
    
    def soft_delete(self):
        """Mark record as deleted."""
        self.is_deleted = True
        self.deleted_at = datetime.utcnow()
    
    def restore(self):
        """Restore soft deleted record."""
        self.is_deleted = False
        self.deleted_at = None


class AuditMixin:
    """
    Mixin that adds audit fields to models.
    """
    
    @declared_attr
    def created_by(cls):
        return Column(String(255), nullable=True)
    
    @declared_attr
    def updated_by(cls):
        return Column(String(255), nullable=True)
    
    @declared_attr
    def version(cls):
        return Column(String(50), nullable=True)


class MetadataMixin:
    """
    Mixin that adds metadata field for storing additional information.
    """
    
    @declared_attr
    def metadata_(cls):
        return Column(
            "metadata",  # Use quoted name to avoid conflict with SQLAlchemy metadata
            Text,
            nullable=True,
            comment="JSON metadata for additional information",
        )


class BaseModel(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """
    Base model class that includes common fields and functionality.
    """
    
    __abstract__ = True
    
    def to_dict(self, exclude_fields: set = None) -> Dict[str, Any]:
        """
        Convert model instance to dictionary.
        
        Args:
            exclude_fields: Set of field names to exclude from the result
            
        Returns:
            Dictionary representation of the model
        """
        exclude_fields = exclude_fields or set()
        result = {}
        
        for column in self.__table__.columns:
            if column.name not in exclude_fields:
                value = getattr(self, column.name)
                # Handle datetime serialization
                if isinstance(value, datetime):
                    value = value.isoformat()
                # Handle UUID serialization
                elif isinstance(value, uuid.UUID):
                    value = str(value)
                result[column.name] = value
        
        return result
    
    def update_from_dict(self, data: Dict[str, Any], exclude_fields: set = None):
        """
        Update model instance from dictionary.
        
        Args:
            data: Dictionary with field values
            exclude_fields: Set of field names to exclude from update
        """
        exclude_fields = exclude_fields or {'id', 'created_at', 'updated_at'}
        
        for key, value in data.items():
            if key not in exclude_fields and hasattr(self, key):
                setattr(self, key, value)
    
    @classmethod
    def get_table_name(cls) -> str:
        """Get the table name for this model."""
        return cls.__tablename__
    
    def __repr__(self) -> str:
        """String representation of the model."""
        return f"<{self.__class__.__name__}(id={self.id})>"


class AuditableModel(BaseModel, AuditMixin, MetadataMixin):
    """
    Extended base model with audit and metadata capabilities.
    """
    
    __abstract__ = True
