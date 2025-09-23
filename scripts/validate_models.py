#!/usr/bin/env python3
"""
Model validation script for Trading Backtest API.
"""
import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.models.base import Base
from app.models import (
    Symbol, Price, Indicator,
    Backtest, Trade, DailyPosition, Metric,
    JobRun, JobQueue
)
from app.utils.logging import get_logger

logger = get_logger(__name__)


def validate_models():
    """Validate all SQLAlchemy models."""
    logger.info("Starting model validation...")
    
    # Check if all models are properly registered
    tables = Base.metadata.tables
    expected_tables = {
        'symbols', 'prices', 'indicators',
        'backtests', 'trades', 'daily_positions', 'metrics',
        'job_runs', 'job_queues'
    }
    
    actual_tables = set(tables.keys())
    
    logger.info(f"Expected tables: {sorted(expected_tables)}")
    logger.info(f"Actual tables: {sorted(actual_tables)}")
    
    # Check for missing tables
    missing_tables = expected_tables - actual_tables
    if missing_tables:
        logger.error(f"Missing tables: {missing_tables}")
        return False
    
    # Check for extra tables
    extra_tables = actual_tables - expected_tables
    if extra_tables:
        logger.warning(f"Extra tables: {extra_tables}")
    
    # Validate each model
    models_to_validate = [
        (Symbol, 'symbols'),
        (Price, 'prices'),
        (Indicator, 'indicators'),
        (Backtest, 'backtests'),
        (Trade, 'trades'),
        (DailyPosition, 'daily_positions'),
        (Metric, 'metrics'),
        (JobRun, 'job_runs'),
        (JobQueue, 'job_queues'),
    ]
    
    for model_class, table_name in models_to_validate:
        if not validate_model(model_class, table_name):
            return False
    
    logger.info("All models validated successfully!")
    return True


def validate_model(model_class, table_name):
    """Validate a specific model."""
    logger.info(f"Validating model: {model_class.__name__}")
    
    try:
        # Check if table exists in metadata
        if table_name not in Base.metadata.tables:
            logger.error(f"Table {table_name} not found in metadata")
            return False
        
        table = Base.metadata.tables[table_name]
        
        # Check if model has required attributes
        required_attrs = ['__tablename__', 'id']
        for attr in required_attrs:
            if not hasattr(model_class, attr):
                logger.error(f"Model {model_class.__name__} missing attribute: {attr}")
                return False
        
        # Check if tablename matches
        if model_class.__tablename__ != table_name:
            logger.error(f"Model {model_class.__name__} tablename mismatch: {model_class.__tablename__} != {table_name}")
            return False
        
        # Check primary key
        primary_keys = [col.name for col in table.primary_key.columns]
        if 'id' not in primary_keys:
            logger.error(f"Table {table_name} missing 'id' primary key")
            return False
        
        # Check for common fields in base models
        if hasattr(model_class, 'created_at'):
            if 'created_at' not in table.columns:
                logger.error(f"Table {table_name} missing 'created_at' column")
                return False
        
        if hasattr(model_class, 'updated_at'):
            if 'updated_at' not in table.columns:
                logger.error(f"Table {table_name} missing 'updated_at' column")
                return False
        
        # Check relationships
        if hasattr(model_class, '__mapper__'):
            relationships = model_class.__mapper__.relationships
            for rel_name, relationship in relationships.items():
                logger.info(f"  Relationship: {rel_name} -> {relationship.mapper.class_.__name__}")
        
        # Check constraints
        constraints = table.constraints
        logger.info(f"  Constraints: {len(constraints)}")
        
        # Check indexes
        indexes = table.indexes
        logger.info(f"  Indexes: {len(indexes)}")
        
        logger.info(f"Model {model_class.__name__} validated successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error validating model {model_class.__name__}: {e}")
        return False


def show_model_info():
    """Show detailed information about all models."""
    logger.info("=== MODEL INFORMATION ===")
    
    for table_name, table in Base.metadata.tables.items():
        logger.info(f"\nTable: {table_name}")
        logger.info(f"  Columns: {len(table.columns)}")
        
        for column in table.columns:
            nullable = "NULL" if column.nullable else "NOT NULL"
            default = f" DEFAULT {column.default}" if column.default else ""
            logger.info(f"    {column.name}: {column.type} {nullable}{default}")
        
        if table.constraints:
            logger.info(f"  Constraints:")
            for constraint in table.constraints:
                logger.info(f"    {type(constraint).__name__}: {constraint}")
        
        if table.indexes:
            logger.info(f"  Indexes:")
            for index in table.indexes:
                columns = [col.name for col in index.columns]
                logger.info(f"    {index.name}: {columns}")


def check_enum_types():
    """Check if all enum types are properly defined."""
    logger.info("Checking enum types...")
    
    from app.models.data_models import DataFrequency, DataSource, SymbolType
    from app.models.backtest_models import BacktestStatus, StrategyType, OrderType, OrderSide, TradeStatus
    from app.models.job_models import JobStatus, JobType, JobPriority
    
    enums_to_check = [
        (DataFrequency, "DataFrequency"),
        (DataSource, "DataSource"),
        (SymbolType, "SymbolType"),
        (BacktestStatus, "BacktestStatus"),
        (StrategyType, "StrategyType"),
        (OrderType, "OrderType"),
        (OrderSide, "OrderSide"),
        (TradeStatus, "TradeStatus"),
        (JobStatus, "JobStatus"),
        (JobType, "JobType"),
        (JobPriority, "JobPriority"),
    ]
    
    for enum_class, enum_name in enums_to_check:
        logger.info(f"  {enum_name}: {list(enum_class)}")
    
    logger.info("Enum types checked successfully")


def main():
    """Main function."""
    if len(sys.argv) > 1 and sys.argv[1] == "info":
        show_model_info()
        check_enum_types()
    else:
        success = validate_models()
        check_enum_types()
        
        if success:
            logger.info("✅ All validations passed!")
            sys.exit(0)
        else:
            logger.error("❌ Validation failed!")
            sys.exit(1)


if __name__ == "__main__":
    main()
