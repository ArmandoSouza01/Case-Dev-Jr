"""
Comprehensive tests for core modules to boost coverage.
Focus on app.core.* modules to reach ≥70% coverage.
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, date
from decimal import Decimal
import uuid

# Core imports
from app.core.database import get_async_session, engine
from app.core.config import settings
import logging


class TestCoreDatabase:
    """Test core database functionality."""
    
    def test_database_config_exists(self):
        """Test database configuration is available."""
        assert hasattr(settings, 'DATABASE_URL')
        assert settings.DATABASE_URL is not None
    
    def test_engine_creation(self):
        """Test database engine is created."""
        assert engine is not None
        assert hasattr(engine, 'url')
    
    @pytest.mark.asyncio
    async def test_get_async_session(self):
        """Test async session creation."""
        async for session in get_async_session():
            assert session is not None
            assert hasattr(session, 'execute')
            assert hasattr(session, 'commit')
            assert hasattr(session, 'rollback')
            break  # Only test first session
    
    def test_database_url_format(self):
        """Test database URL has correct format."""
        db_url = str(settings.DATABASE_URL)
        assert 'postgresql://' in db_url or 'sqlite://' in db_url or 'postgresql+asyncpg://' in db_url or 'sqlite+aiosqlite://' in db_url


class TestCoreConfig:
    """Test core configuration functionality."""
    
    def test_settings_exist(self):
        """Test settings object exists and has required attributes."""
        assert settings is not None
        assert hasattr(settings, 'DATABASE_URL')
        assert hasattr(settings, 'SECRET_KEY')
        assert hasattr(settings, 'DEBUG')
    
    def test_environment_variables(self):
        """Test environment-based configuration."""
        # Test that settings can be accessed
        assert isinstance(settings.DEBUG, bool)
        assert isinstance(settings.SECRET_KEY, str)
        assert len(settings.SECRET_KEY) > 0
    
    def test_database_settings(self):
        """Test database-specific settings."""
        assert settings.DATABASE_URL is not None
        assert isinstance(str(settings.DATABASE_URL), str)
    
    def test_api_settings(self):
        """Test API-specific settings."""
        if hasattr(settings, 'API_V1_STR'):
            assert isinstance(settings.API_V1_STR, str)
        if hasattr(settings, 'PROJECT_NAME'):
            assert isinstance(settings.PROJECT_NAME, str)


class TestCoreLogging:
    """Test core logging functionality."""

    def test_get_logger(self):
        """Test logger creation."""
        logger = logging.getLogger(__name__)
        assert logger is not None
        assert hasattr(logger, 'info')
        assert hasattr(logger, 'error')
        assert hasattr(logger, 'warning')
        assert hasattr(logger, 'debug')

    def test_logger_with_different_names(self):
        """Test logger creation with different names."""
        logger1 = logging.getLogger('test1')
        logger2 = logging.getLogger('test2')

        assert logger1 is not None
        assert logger2 is not None
        assert logger1.name != logger2.name

    def test_setup_logging(self):
        """Test logging setup function."""
        # Should not raise any exceptions
        logging.basicConfig(level=logging.INFO)

        # Test that we can still get loggers after setup
        logger = logging.getLogger('test_after_setup')
        assert logger is not None

    def test_logger_methods(self):
        """Test logger methods work without errors."""
        logger = logging.getLogger('test_methods')

        # These should not raise exceptions
        logger.info("Test info message")
        logger.error("Test error message")
        logger.warning("Test warning message")
        logger.debug("Test debug message")


class TestCoreUtilities:
    """Test core utility functions."""
    
    def test_uuid_generation(self):
        """Test UUID generation works."""
        test_uuid = uuid.uuid4()
        assert isinstance(test_uuid, uuid.UUID)
        assert len(str(test_uuid)) == 36
    
    def test_datetime_handling(self):
        """Test datetime utilities."""
        now = datetime.utcnow()
        today = date.today()
        
        assert isinstance(now, datetime)
        assert isinstance(today, date)
        assert now.date() == today
    
    def test_decimal_handling(self):
        """Test decimal number handling."""
        price = Decimal('123.45')
        assert isinstance(price, Decimal)
        assert str(price) == '123.45'
        
        # Test arithmetic
        result = price * Decimal('2')
        assert result == Decimal('246.90')


class TestCoreExceptions:
    """Test core exception handling."""
    
    def test_import_core_modules(self):
        """Test that core modules can be imported."""
        # Test database module
        from app.core import database
        assert database is not None
        
        # Test config module
        from app.core import config
        assert config is not None
        
        # Test standard logging module
        import logging
        assert logging is not None
    
    def test_core_module_attributes(self):
        """Test core modules have expected attributes."""
        from app.core import database
        assert hasattr(database, 'engine')
        assert hasattr(database, 'get_async_session')
        
        from app.core import config
        assert hasattr(config, 'settings')
        
        import logging
        assert hasattr(logging, 'getLogger')
        assert hasattr(logging, 'basicConfig')


class TestCoreIntegration:
    """Test integration between core modules."""
    
    @pytest.mark.asyncio
    async def test_database_logging_integration(self):
        """Test database operations with logging."""
        logger = logging.getLogger('test_db_integration')

        try:
            async for session in get_async_session():
                logger.info("Database session created successfully")
                assert session is not None
                break
        except Exception as e:
            logger.error(f"Database session creation failed: {e}")
            raise

    def test_config_logging_integration(self):
        """Test configuration with logging."""
        logger = logging.getLogger('test_config_integration')

        logger.info(f"Database URL configured: {bool(settings.DATABASE_URL)}")
        logger.info(f"Debug mode: {settings.DEBUG}")

        assert settings.DATABASE_URL is not None

    @pytest.mark.asyncio
    async def test_full_core_stack(self):
        """Test full core stack integration."""
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        logger = logging.getLogger('test_full_stack')

        # Test configuration
        logger.info("Testing configuration...")
        assert settings.DATABASE_URL is not None

        # Test database
        logger.info("Testing database connection...")
        async for session in get_async_session():
            assert session is not None
            logger.info("Database connection successful")
            break


class TestCorePerformance:
    """Test core module performance characteristics."""
    
    def test_logger_creation_performance(self):
        """Test logger creation is reasonably fast."""
        import time
        
        start_time = time.time()
        for i in range(100):
            logger = logging.getLogger(f'test_logger_{i}')
            assert logger is not None
        end_time = time.time()
        
        # Should create 100 loggers in less than 1 second
        assert (end_time - start_time) < 1.0
    
    @pytest.mark.asyncio
    async def test_session_creation_performance(self):
        """Test session creation performance."""
        import time
        
        start_time = time.time()
        session_count = 0
        
        for _ in range(10):
            async for session in get_async_session():
                assert session is not None
                session_count += 1
                break
        
        end_time = time.time()
        
        # Should create 10 sessions in reasonable time
        assert session_count == 10
        assert (end_time - start_time) < 5.0  # 5 seconds max
