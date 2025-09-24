"""
Simple tests for ML service classes.
"""
import pytest
from unittest.mock import Mock, AsyncMock
import pandas as pd
import numpy as np

from app.services.ml_service import FeatureEngineer, ModelTrainer, ModelPredictor


class TestFeatureEngineer:
    """Test FeatureEngineer class."""

    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        return AsyncMock()

    def test_feature_engineer_init(self, mock_session):
        """Test FeatureEngineer initialization."""
        engineer = FeatureEngineer(mock_session)
        assert engineer is not None
        assert hasattr(engineer, 'price_service')

    def test_feature_engineer_without_session(self):
        """Test FeatureEngineer initialization without session."""
        engineer = FeatureEngineer()
        assert engineer is not None


class TestModelTrainer:
    """Test ModelTrainer class."""

    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        return AsyncMock()

    def test_model_trainer_init(self, mock_session):
        """Test ModelTrainer initialization."""
        trainer = ModelTrainer(mock_session)
        assert trainer is not None

    def test_model_trainer_without_session(self):
        """Test ModelTrainer initialization without session."""
        trainer = ModelTrainer()
        assert trainer is not None


class TestModelPredictor:
    """Test ModelPredictor class."""

    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        return AsyncMock()

    def test_model_predictor_init(self, mock_session):
        """Test ModelPredictor initialization."""
        predictor = ModelPredictor(mock_session)
        assert predictor is not None

    def test_model_predictor_without_session(self):
        """Test ModelPredictor initialization without session."""
        predictor = ModelPredictor()
        assert predictor is not None


class TestMLServiceIntegration:
    """Test integration between ML service classes."""

    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        return AsyncMock()

    def test_all_services_can_be_instantiated(self, mock_session):
        """Test that all ML services can be instantiated together."""
        engineer = FeatureEngineer(mock_session)
        trainer = ModelTrainer(mock_session)
        predictor = ModelPredictor(mock_session)

        assert engineer is not None
        assert trainer is not None
        assert predictor is not None

        # All should have base service attributes
        assert hasattr(engineer, 'log_info')
        assert hasattr(trainer, 'log_info')
        assert hasattr(predictor, 'log_info')

    def test_services_inheritance(self):
        """Test that ML services properly inherit from BaseService."""
        from app.services.base import BaseService

        engineer = FeatureEngineer()
        trainer = ModelTrainer()
        predictor = ModelPredictor()

        assert isinstance(engineer, BaseService)
        assert isinstance(trainer, BaseService)
        assert isinstance(predictor, BaseService)