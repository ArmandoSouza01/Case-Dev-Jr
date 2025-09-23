"""
Tests for backtest service.
"""
import pytest
from datetime import date, datetime
from unittest.mock import Mock, patch, AsyncMock
import pandas as pd
import numpy as np

from app.services.backtest_service import (
    BacktestManager, BacktestEngine, ResultCalculator,
    BacktestRepository, TradeRepository, DailyPositionRepository, MetricRepository
)
from app.schemas.backtest_schemas import BacktestCreate, BacktestStatus
from app.models.backtest_models import Backtest
from app.services.base import NotFoundError, BacktestServiceException


class TestBacktestRepository:
    """Test backtest repository."""

    @pytest.mark.asyncio
    async def test_create_backtest(self, test_session):
        """Test creating a backtest."""
        repo = BacktestRepository(test_session)

        backtest_data = {
            "ticker": "AAPL",
            "start_date": date(2023, 1, 1),
            "end_date": date(2023, 3, 31),
            "strategy_type": "trend_following",
            "strategy_params_json": {"fast": 10, "slow": 30},
            "initial_cash": 100000.0,
            "commission": 0.001,
            "status": "pending"
        }

        backtest = await repo.create(backtest_data)

        assert backtest.id is not None
        assert backtest.ticker == "AAPL"
        assert backtest.status == "pending"

    @pytest.mark.asyncio
    async def test_get_backtest_by_id(self, test_session):
        """Test getting backtest by ID."""
        repo = BacktestRepository(test_session)

        # Create a backtest first
        backtest_data = {
            "ticker": "AAPL",
            "start_date": date(2023, 1, 1),
            "end_date": date(2023, 3, 31),
            "strategy_type": "trend_following",
            "initial_cash": 100000.0,
            "commission": 0.001,
            "status": "pending"
        }

        created_backtest = await repo.create(backtest_data)
        backtest_id = str(created_backtest.id)

        # Get the backtest
        retrieved_backtest = await repo.get_by_id(backtest_id)

        assert retrieved_backtest is not None
        assert retrieved_backtest.id == created_backtest.id
        assert retrieved_backtest.ticker == "AAPL"


class TestBacktestEngine:
    """Test backtest engine."""

    @pytest.fixture
    def mock_price_data(self):
        """Mock price data for testing."""
        dates = pd.date_range('2023-01-01', '2023-01-31', freq='D')
        data = []

        base_price = 150.0
        for i, date in enumerate(dates):
            price = base_price + np.random.randn() * 2
            data.append({
                'date': date.date(),
                'open': price,
                'high': price + abs(np.random.randn()),
                'low': price - abs(np.random.randn()),
                'close': price + np.random.randn() * 0.5,
                'volume': int(1000000 + np.random.randn() * 100000)
            })

        return data

    @pytest.mark.asyncio
    async def test_run_backtest_success(self, test_session, mock_price_data):
        """Test successful backtest execution."""
        engine = BacktestEngine(test_session)

        # Mock the price service
        with patch.object(engine.price_service, 'get_price_data') as mock_get_price:
            mock_get_price.return_value = [
                Mock(date=item['date'], open=item['open'], high=item['high'],
                     low=item['low'], close=item['close'], volume=item['volume'])
                for item in mock_price_data
            ]

            backtest_config = BacktestCreate(
                ticker="AAPL",
                start_date=date(2023, 1, 1),
                end_date=date(2023, 1, 31),
                strategy_type="trend_following",
                strategy_params={"fast": 5, "slow": 10},
                initial_cash=100000.0,
                commission=0.001
            )

            results = await engine.run_backtest(backtest_config, "test-id")

            assert 'trades' in results
            assert 'daily_positions' in results
            assert 'metrics' in results
            assert 'initial_value' in results
            assert 'final_value' in results

            # Check metrics structure
            metrics = results['metrics']
            assert 'total_return' in metrics
            assert 'sharpe_ratio' in metrics
            assert 'max_drawdown' in metrics
            assert 'total_trades' in metrics

    @pytest.mark.asyncio
    async def test_run_backtest_no_data(self, test_session):
        """Test backtest with no price data."""
        engine = BacktestEngine(test_session)

        # Mock empty price data
        with patch.object(engine.price_service, 'get_price_data') as mock_get_price:
            mock_get_price.return_value = []

            backtest_config = BacktestCreate(
                ticker="INVALID",
                start_date=date(2023, 1, 1),
                end_date=date(2023, 1, 31),
                strategy_type="trend_following"
            )

            with pytest.raises(BacktestServiceException, match="No price data available"):
                await engine.run_backtest(backtest_config, "test-id")


class TestResultCalculator:
    """Test result calculator."""

    @pytest.fixture
    def sample_trades(self):
        """Sample trade data."""
        return [
            {
                'date': datetime(2023, 1, 5),
                'side': 'buy',
                'price': 150.0,
                'size': 100,
                'commission': 0.15,
                'pnl': None
            },
            {
                'date': datetime(2023, 1, 10),
                'side': 'sell',
                'price': 155.0,
                'size': 100,
                'commission': 0.15,
                'pnl': 500.0
            },
            {
                'date': datetime(2023, 1, 15),
                'side': 'buy',
                'price': 152.0,
                'size': 100,
                'commission': 0.15,
                'pnl': None
            },
            {
                'date': datetime(2023, 1, 20),
                'side': 'sell',
                'price': 148.0,
                'size': 100,
                'commission': 0.15,
                'pnl': -400.0
            }
        ]

    @pytest.fixture
    def sample_positions(self):
        """Sample position data."""
        return [
            {
                'date': date(2023, 1, 1),
                'position_size': 0,
                'cash': 100000.0,
                'equity': 100000.0
            },
            {
                'date': date(2023, 1, 5),
                'position_size': 100,
                'cash': 85000.0,
                'equity': 100000.0
            },
            {
                'date': date(2023, 1, 10),
                'position_size': 0,
                'cash': 100500.0,
                'equity': 100500.0
            },
            {
                'date': date(2023, 1, 15),
                'position_size': 100,
                'cash': 85200.0,
                'equity': 100000.0
            },
            {
                'date': date(2023, 1, 20),
                'position_size': 0,
                'cash': 99600.0,
                'equity': 99600.0
            }
        ]

    def test_calculate_metrics(self, sample_trades, sample_positions):
        """Test metrics calculation."""
        calculator = ResultCalculator()

        metrics = calculator.calculate_metrics(
            trades=sample_trades,
            daily_positions=sample_positions,
            initial_cash=100000.0
        )

        # Check basic metrics
        assert 'total_return' in metrics
        assert 'sharpe_ratio' in metrics
        assert 'max_drawdown' in metrics
        assert 'total_trades' in metrics
        assert 'winning_trades' in metrics
        assert 'losing_trades' in metrics
        assert 'win_rate' in metrics

        # Check trade analysis
        assert metrics['total_trades'] == 2  # Only completed trades (sells)
        assert metrics['winning_trades'] == 1
        assert metrics['losing_trades'] == 1
        assert metrics['win_rate'] == 0.5

    def test_analyze_trades(self, sample_trades):
        """Test trade analysis."""
        calculator = ResultCalculator()

        trade_metrics = calculator._analyze_trades(sample_trades)

        assert trade_metrics['total_trades'] == 2
        assert trade_metrics['winning_trades'] == 1
        assert trade_metrics['losing_trades'] == 1
        assert trade_metrics['win_rate'] == 0.5
        assert trade_metrics['largest_winning_trade'] == 500.0
        assert trade_metrics['largest_losing_trade'] == -400.0

    def test_calculate_consecutive_trades(self):
        """Test consecutive trade calculation."""
        calculator = ResultCalculator()

        pnls = [100, 200, -50, -100, -25, 300, 150]
        consecutive = calculator._calculate_consecutive_trades(pnls)

        assert consecutive['max_wins'] == 2  # First two trades
        assert consecutive['max_losses'] == 3  # Three consecutive losses

    def test_empty_metrics(self):
        """Test metrics calculation with empty data."""
        calculator = ResultCalculator()

        metrics = calculator.calculate_metrics([], [], 100000.0)

        # Should return zero values
        assert metrics['total_return'] == 0
        assert metrics['total_trades'] == 0
        assert metrics['win_rate'] == 0


class TestBacktestManager:
    """Test backtest manager."""

    @pytest.mark.asyncio
    async def test_create_backtest(self, test_session):
        """Test backtest creation."""
        manager = BacktestManager(test_session)

        # Mock symbol service
        with patch.object(manager.symbol_service, 'get_symbol_by_ticker') as mock_get_symbol:
            mock_symbol = Mock()
            mock_symbol.id = "symbol-id"
            mock_get_symbol.return_value = mock_symbol

            backtest_data = BacktestCreate(
                ticker="AAPL",
                start_date=date(2023, 1, 1),
                end_date=date(2023, 3, 31),
                strategy_type="trend_following",
                strategy_params={"fast": 10, "slow": 30}
            )

            backtest = await manager.create_backtest(backtest_data)

            assert backtest.ticker == "AAPL"
            assert backtest.status == BacktestStatus.PENDING

    @pytest.mark.asyncio
    async def test_create_backtest_symbol_not_found(self, test_session):
        """Test backtest creation with non-existent symbol."""
        manager = BacktestManager(test_session)

        # Mock symbol service to return None
        with patch.object(manager.symbol_service, 'get_symbol_by_ticker') as mock_get_symbol:
            mock_get_symbol.return_value = None

            backtest_data = BacktestCreate(
                ticker="INVALID",
                start_date=date(2023, 1, 1),
                end_date=date(2023, 3, 31),
                strategy_type="trend_following"
            )

            with pytest.raises(NotFoundError, match="Symbol INVALID not found"):
                await manager.create_backtest(backtest_data)

    @pytest.mark.asyncio
    async def test_get_backtest_results(self, test_session):
        """Test getting backtest results."""
        manager = BacktestManager(test_session)

        # Create a mock backtest
        mock_backtest = Mock()
        mock_backtest.id = "backtest-id"
        mock_backtest.ticker = "AAPL"
        mock_backtest.start_date = date(2023, 1, 1)
        mock_backtest.end_date = date(2023, 3, 31)
        mock_backtest.strategy_type = "trend_following"
        mock_backtest.strategy_params_json = {"fast": 10, "slow": 30}
        mock_backtest.initial_cash = 100000.0
        mock_backtest.commission = 0.001
        mock_backtest.status = BacktestStatus.COMPLETED
        mock_backtest.created_at = datetime.now()
        mock_backtest.updated_at = datetime.now()

        with patch.object(manager.backtest_repo, 'get_by_id') as mock_get_backtest:
            mock_get_backtest.return_value = mock_backtest

            with patch.object(manager.trade_repo, 'get_trades_by_backtest') as mock_get_trades:
                mock_get_trades.return_value = []

                with patch.object(manager.position_repo, 'get_positions_by_backtest') as mock_get_positions:
                    mock_get_positions.return_value = []

                    with patch.object(manager.metric_repo, 'get_metrics_by_backtest') as mock_get_metrics:
                        mock_get_metrics.return_value = None

                        result = await manager.get_backtest_results("backtest-id")

                        assert result.ticker == "AAPL"
                        assert result.status == BacktestStatus.COMPLETED


@pytest.mark.integration
class TestBacktestServiceIntegration:
    """Integration tests for backtest service."""

    @pytest.mark.asyncio
    async def test_full_backtest_lifecycle(self, test_session):
        """Test complete backtest lifecycle."""
        manager = BacktestManager(test_session)

        # Mock dependencies
        with patch.object(manager.symbol_service, 'get_symbol_by_ticker') as mock_symbol:
            mock_symbol.return_value = Mock(id="symbol-id")

            with patch.object(manager.backtest_engine, 'run_backtest') as mock_engine:
                mock_engine.return_value = {
                    'trades': [],
                    'daily_positions': [{
                        'date': date(2023, 1, 1),
                        'position_size': 0,
                        'cash': 100000.0,
                        'equity': 100000.0
                    }],
                    'metrics': {
                        'total_return': 0.0,
                        'sharpe_ratio': 0.0,
                        'max_drawdown': 0.0,
                        'win_rate': 0.0,
                        'avg_trade_return': 0.0,
                        'total_trades': 0,
                        'winning_trades': 0,
                        'losing_trades': 0
                    },
                    'initial_value': 100000.0,
                    'final_value': 100000.0
                }

                # Create backtest
                backtest_data = BacktestCreate(
                    ticker="AAPL",
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 1, 31),
                    strategy_type="trend_following"
                )

                backtest = await manager.create_backtest(backtest_data)
                assert backtest.status == BacktestStatus.PENDING

                # Run backtest
                result = await manager.run_backtest_async(str(backtest.id))
                assert result.status == BacktestStatus.COMPLETED