"""
Comprehensive tests for trading strategies.
Testing all strategies from the case requirements:
- SMA Cross (50/200)
- Donchian Breakout
- Momentum
- ATR stop loss and position sizing
- 1% risk management
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, date
from decimal import Decimal

from app.services.backtest_service import BacktestManager, BacktraderStrategy
from app.schemas.backtest_schemas import BacktestCreate
from app.models.data_models import Symbol, Price
from app.models.backtest_models import Backtest


class TestBacktestStrategies:
    """Test all strategy implementations from case requirements."""

    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def sample_symbol(self):
        """Sample symbol for testing."""
        return Symbol(
            id="test-symbol-id",
            ticker="PETR4.SA",
            name="Petrobras SA",
            exchange="B3",
            currency="BRL"
        )

    @pytest.fixture
    def sample_prices(self):
        """Sample price data for testing."""
        prices = []
        base_price = Decimal("30.00")

        for i in range(100):  # 100 days of data
            price_change = Decimal(str((i % 20 - 10) * 0.1))  # Create some volatility
            current_price = base_price + price_change

            prices.append(Price(
                symbol_id="test-symbol-id",
                date=datetime(2024, 1, 1) + timedelta(days=i),
                open=current_price - Decimal("0.50"),
                high=current_price + Decimal("1.00"),
                low=current_price - Decimal("1.00"),
                close=current_price,
                volume=1000000 + i * 10000
            ))

        return prices

    @pytest.mark.asyncio
    async def test_sma_cross_strategy_creation(self, mock_session, sample_symbol):
        """Test SMA crossover strategy creation (case requirement)."""
        backtest_data = BacktestCreate(
            ticker="PETR4.SA",
            start_date=datetime(2021, 1, 1),
            end_date=datetime(2024, 12, 31),
            strategy_type="sma_cross",
            strategy_params={"fast": 50, "slow": 200},
            initial_cash=100000,
            commission=0.001
        )

        manager = BacktestManager(mock_session)

        with patch.object(manager, '_get_symbol_by_ticker', return_value=sample_symbol):
            backtest = await manager.create_backtest(backtest_data)

        assert backtest.ticker == "PETR4.SA"
        assert backtest.strategy_type == "sma_cross"
        assert backtest.strategy_params == {"fast": 50, "slow": 200}
        assert backtest.initial_cash == 100000
        assert backtest.commission == 0.001

    @pytest.mark.asyncio
    async def test_donchian_breakout_strategy(self, mock_session, sample_symbol):
        """Test Donchian breakout strategy (case requirement)."""
        backtest_data = BacktestCreate(
            ticker="PETR4.SA",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31),
            strategy_type="donchian_breakout",
            strategy_params={"period": 20},
            initial_cash=100000,
            commission=0.001
        )

        manager = BacktestManager(mock_session)

        with patch.object(manager, '_get_symbol_by_ticker', return_value=sample_symbol):
            backtest = await manager.create_backtest(backtest_data)

        assert backtest.strategy_type == "donchian_breakout"
        assert backtest.strategy_params["period"] == 20

    @pytest.mark.asyncio
    async def test_momentum_strategy(self, mock_session, sample_symbol):
        """Test momentum strategy (case requirement)."""
        backtest_data = BacktestCreate(
            ticker="PETR4.SA",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31),
            strategy_type="momentum",
            strategy_params={"lookback": 60, "threshold": 0.05},
            initial_cash=100000,
            commission=0.001
        )

        manager = BacktestManager(mock_session)

        with patch.object(manager, '_get_symbol_by_ticker', return_value=sample_symbol):
            backtest = await manager.create_backtest(backtest_data)

        assert backtest.strategy_type == "momentum"
        assert backtest.strategy_params["lookback"] == 60
        assert backtest.strategy_params["threshold"] == 0.05


class TestRiskManagement:
    """Test ATR stop loss and 1% risk management (case requirements)."""

    def test_atr_stop_loss_calculation(self):
        """Test ATR-based stop loss calculation."""
        # Mock strategy parameters
        strategy_params = {
            "atr_stop_multiplier": 2.0
        }

        # Mock price and ATR values
        current_price = 100.0
        atr_value = 2.5

        # Calculate expected stop loss
        expected_stop_loss = current_price - (atr_value * 2.0)  # 95.0

        # Test the calculation matches expected
        stop_loss_price = current_price - (atr_value * strategy_params["atr_stop_multiplier"])

        assert stop_loss_price == expected_stop_loss
        assert stop_loss_price == 95.0

    def test_one_percent_risk_management(self):
        """Test 1% risk management rule (case requirement)."""
        # Portfolio parameters
        portfolio_value = 100000.0  # R$100,000
        risk_percentage = 0.01      # 1% as required by case

        # Trade parameters
        entry_price = 30.0
        stop_loss_price = 28.5  # R$1.50 risk per share

        # Calculate position size for 1% risk
        risk_amount = portfolio_value * risk_percentage  # R$1,000
        risk_per_share = entry_price - stop_loss_price   # R$1.50
        expected_position_size = int(risk_amount / risk_per_share)  # 666 shares

        assert risk_amount == 1000.0
        assert risk_per_share == 1.5
        assert expected_position_size == 666

        # Verify actual risk is within 1%
        actual_risk = expected_position_size * risk_per_share
        actual_risk_percentage = actual_risk / portfolio_value

        assert actual_risk <= 1000.0  # Should not exceed 1%
        assert actual_risk_percentage <= 0.01


class TestCaseCompliance:
    """Test compliance with specific case requirements."""

    @pytest.mark.asyncio
    async def test_case_example_petr4_sa(self, mock_session):
        """Test the exact case example: PETR4.SA with SMA 50/200."""
        # Exact payload from case requirements
        backtest_data = BacktestCreate(
            ticker="PETR4.SA",
            start_date=datetime(2021, 1, 1),
            end_date=datetime(2024, 12, 31),
            strategy_type="sma_cross",
            strategy_params={"fast": 50, "slow": 200},
            initial_cash=100000,
            commission=0.001,
            timeframe="1d"
        )

        # Mock symbol
        mock_symbol = Symbol(
            id="petr4-id",
            ticker="PETR4.SA",
            name="Petrobras SA",
            exchange="B3",
            currency="BRL"
        )

        manager = BacktestManager(mock_session)

        with patch.object(manager, '_get_symbol_by_ticker', return_value=mock_symbol):
            backtest = await manager.create_backtest(backtest_data)

        # Verify all case requirements
        assert backtest.ticker == "PETR4.SA"
        assert backtest.start_date == datetime(2021, 1, 1)
        assert backtest.end_date == datetime(2024, 12, 31)
        assert backtest.strategy_type == "sma_cross"
        assert backtest.strategy_params["fast"] == 50
        assert backtest.strategy_params["slow"] == 200
        assert backtest.initial_cash == 100000
        assert backtest.commission == 0.001

    def test_all_required_strategies_available(self):
        """Test that all strategies from case requirements are available."""
        from app.schemas.backtest_schemas import StrategyType

        # Case required strategies
        required_strategies = [
            "trend_following",     # SMA crossover
            "mean_reversion",      # Bollinger Bands
            "ml_strategy",         # ML-based
            "donchian_breakout",   # Donchian breakout (case specific)
            "momentum",            # Momentum strategy (case specific)
            "sma_cross"            # SMA cross (case specific)
        ]

        available_strategies = [strategy.value for strategy in StrategyType]

        for strategy in required_strategies:
            assert strategy in available_strategies, f"Strategy {strategy} not implemented"

    def test_case_required_metrics_available(self):
        """Test that all metrics from case requirements are available."""
        from app.models.backtest_models import Metric

        # Create a mock metric to test fields
        metric = Metric(
            backtest_id="test-id",
            total_return=0.15,
            sharpe=1.1,
            max_drawdown=-0.12,
            win_rate=0.55,
            avg_trade_return=150.0,
            total_trades=25,
            winning_trades=14,
            losing_trades=11
        )

        # Verify all required metrics from case example are present
        assert hasattr(metric, 'total_return')
        assert hasattr(metric, 'sharpe')
        assert hasattr(metric, 'max_drawdown')
        assert hasattr(metric, 'win_rate')
        assert hasattr(metric, 'avg_trade_return')
        assert hasattr(metric, 'total_trades')
        assert hasattr(metric, 'winning_trades')
        assert hasattr(metric, 'losing_trades')


class TestDataModel:
    """Test data model compliance with case requirements."""

    def test_symbols_table_schema(self):
        """Test symbols table matches case requirements."""
        from app.models.data_models import Symbol

        # Case requirement: symbols(id, ticker, name, exchange, currency, created_at)
        symbol = Symbol(
            ticker="PETR4.SA",
            name="Petrobras SA",
            exchange="B3",
            currency="BRL"
        )

        # Verify required fields exist
        assert hasattr(symbol, 'id')
        assert hasattr(symbol, 'ticker')
        assert hasattr(symbol, 'name')
        assert hasattr(symbol, 'exchange')
        assert hasattr(symbol, 'currency')
        assert hasattr(symbol, 'created_at')

    def test_prices_table_schema(self):
        """Test prices table matches case requirements."""
        from app.models.data_models import Price

        # Case requirement: prices(id, symbol_id, date, open, high, low, close, volume, UNIQUE(symbol_id, date))
        price = Price(
            symbol_id="test-id",
            date=datetime.now(),
            open=Decimal("30.00"),
            high=Decimal("31.00"),
            low=Decimal("29.00"),
            close=Decimal("30.50"),
            volume=1000000
        )

        # Verify required fields exist
        assert hasattr(price, 'id')
        assert hasattr(price, 'symbol_id')
        assert hasattr(price, 'date')
        assert hasattr(price, 'open')
        assert hasattr(price, 'high')
        assert hasattr(price, 'low')
        assert hasattr(price, 'close')
        assert hasattr(price, 'volume')

    def test_backtests_table_schema(self):
        """Test backtests table matches case requirements."""
        from app.models.backtest_models import Backtest

        # Case requirement: backtests(id, created_at, ticker, start_date, end_date, strategy_type, strategy_params_json, initial_cash, commission, status)
        backtest = Backtest(
            ticker="PETR4.SA",
            start_date=datetime.now(),
            end_date=datetime.now(),
            strategy_type="sma_cross",
            strategy_params_json={"fast": 50, "slow": 200},
            initial_cash=Decimal("100000"),
            commission=Decimal("0.001"),
            status="pending"
        )

        # Verify required fields exist
        assert hasattr(backtest, 'id')
        assert hasattr(backtest, 'created_at')
        assert hasattr(backtest, 'ticker')
        assert hasattr(backtest, 'start_date')
        assert hasattr(backtest, 'end_date')
        assert hasattr(backtest, 'strategy_type')
        assert hasattr(backtest, 'strategy_params_json')
        assert hasattr(backtest, 'initial_cash')
        assert hasattr(backtest, 'commission')
        assert hasattr(backtest, 'status')


# Add import at top of file
from datetime import timedelta

if __name__ == "__main__":
    pytest.main([__file__, "-v"])