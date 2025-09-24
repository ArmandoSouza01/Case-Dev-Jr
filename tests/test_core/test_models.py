"""
Tests for model validation and functionality.
"""
import pytest
from datetime import datetime
from decimal import Decimal

from app.models.data_models import Symbol, Price, Indicator
from app.models.backtest_models import Backtest, Trade, DailyPosition, Metric
from app.models.backtest_models import StrategyType, BacktestStatus


class TestDataModels:
    """Test data model validation and behavior."""

    def test_symbol_creation(self):
        """Test Symbol model creation and validation."""
        symbol_data = {
            "ticker": "AAPL",
            "name": "Apple Inc.",
            "exchange": "NASDAQ",
            "currency": "USD"
        }

        symbol = Symbol(**symbol_data)
        assert symbol.ticker == "AAPL"
        assert symbol.name == "Apple Inc."
        assert symbol.exchange == "NASDAQ"
        assert symbol.currency == "USD"
        assert str(symbol) == "<Symbol(ticker=AAPL)>"

    def test_symbol_validation(self):
        """Test Symbol model field validation."""
        # Test required fields
        with pytest.raises(TypeError):
            Symbol()  # Missing required fields

        # Test field constraints
        symbol = Symbol(
            ticker="VERY_LONG_TICKER_SYMBOL",  # May be too long depending on constraints
            name="Test Company",
            exchange="NYSE",
            currency="USD"
        )
        assert symbol.ticker == "VERY_LONG_TICKER_SYMBOL"

    def test_price_creation(self):
        """Test Price model creation and validation."""
        from uuid import uuid4

        price_data = {
            "symbol_id": uuid4(),
            "date": datetime(2024, 1, 1),
            "open": Decimal("100.50"),
            "high": Decimal("105.75"),
            "low": Decimal("99.25"),
            "close": Decimal("103.00"),
            "volume": 1500000
        }

        price = Price(**price_data)
        assert price.open == Decimal("100.50")
        assert price.high == Decimal("105.75")
        assert price.low == Decimal("99.25")
        assert price.close == Decimal("103.00")
        assert price.volume == 1500000

    def test_price_ohlc_logic(self):
        """Test OHLC price logic validation."""
        from uuid import uuid4

        # Valid OHLC data
        price = Price(
            symbol_id=uuid4(),
            date=datetime(2024, 1, 1),
            open=Decimal("100.00"),
            high=Decimal("105.00"),  # High should be highest
            low=Decimal("95.00"),    # Low should be lowest
            close=Decimal("102.00"),
            volume=1000000
        )

        # Basic validation - in real app you might have custom validators
        assert price.high >= price.open
        assert price.high >= price.close
        assert price.low <= price.open
        assert price.low <= price.close

    def test_indicator_creation(self):
        """Test Indicator model creation."""
        from uuid import uuid4

        indicator = Indicator(
            symbol_id=uuid4(),
            date=datetime(2024, 1, 1),
            name="SMA_20",
            value=Decimal("102.50")
        )

        assert indicator.name == "SMA_20"
        assert indicator.value == Decimal("102.50")


class TestBacktestModels:
    """Test backtest model validation and behavior."""

    def test_backtest_creation(self):
        """Test Backtest model creation and validation."""
        backtest_data = {
            "ticker": "AAPL",
            "start_date": datetime(2024, 1, 1),
            "end_date": datetime(2024, 6, 30),
            "strategy_type": StrategyType.TREND_FOLLOWING,
            "strategy_params_json": {"fast": 10, "slow": 30},
            "initial_cash": Decimal("100000.00"),
            "commission": Decimal("0.001"),
            "status": BacktestStatus.PENDING
        }

        backtest = Backtest(**backtest_data)
        assert backtest.ticker == "AAPL"
        assert backtest.strategy_type == StrategyType.TREND_FOLLOWING
        assert backtest.status == BacktestStatus.PENDING
        assert backtest.initial_cash == Decimal("100000.00")
        assert str(backtest) == "<Backtest(ticker=AAPL, status=pending)>"

    def test_strategy_type_enum(self):
        """Test StrategyType enum values."""
        assert StrategyType.TREND_FOLLOWING == "trend_following"
        assert StrategyType.MEAN_REVERSION == "mean_reversion"
        assert StrategyType.ML_STRATEGY == "ml_strategy"
        assert StrategyType.DONCHIAN_BREAKOUT == "donchian_breakout"
        assert StrategyType.MOMENTUM == "momentum"
        assert StrategyType.SMA_CROSS == "sma_cross"

    def test_backtest_status_enum(self):
        """Test BacktestStatus enum values."""
        assert BacktestStatus.PENDING == "pending"
        assert BacktestStatus.RUNNING == "running"
        assert BacktestStatus.COMPLETED == "completed"
        assert BacktestStatus.FAILED == "failed"

    def test_trade_creation(self):
        """Test Trade model creation."""
        from uuid import uuid4

        trade_data = {
            "backtest_id": uuid4(),
            "date": datetime(2024, 1, 15),
            "side": "buy",
            "price": Decimal("150.75"),
            "size": 100,
            "commission": Decimal("0.15"),
            "pnl": None  # For buy orders
        }

        trade = Trade(**trade_data)
        assert trade.side == "buy"
        assert trade.price == Decimal("150.75")
        assert trade.size == 100
        assert trade.commission == Decimal("0.15")
        assert trade.pnl is None

    def test_trade_with_pnl(self):
        """Test Trade model with PnL (sell order)."""
        from uuid import uuid4

        trade = Trade(
            backtest_id=uuid4(),
            date=datetime(2024, 1, 20),
            side="sell",
            price=Decimal("155.25"),
            size=100,
            commission=Decimal("0.16"),
            pnl=Decimal("450.00")  # Profit on sell
        )

        assert trade.side == "sell"
        assert trade.pnl == Decimal("450.00")

    def test_daily_position_creation(self):
        """Test DailyPosition model creation."""
        from uuid import uuid4

        position = DailyPosition(
            backtest_id=uuid4(),
            date=datetime(2024, 1, 1),
            position_size=100,
            cash=Decimal("85000.00"),
            equity=Decimal("115000.00"),
            drawdown=Decimal("0.05")  # 5% drawdown
        )

        assert position.position_size == 100
        assert position.cash == Decimal("85000.00")
        assert position.equity == Decimal("115000.00")
        assert position.drawdown == Decimal("0.05")

    def test_metric_creation(self):
        """Test Metric model creation."""
        from uuid import uuid4

        metric = Metric(
            backtest_id=uuid4(),
            total_return=Decimal("0.15"),  # 15% return
            sharpe=Decimal("1.25"),
            max_drawdown=Decimal("0.08"),  # 8% max drawdown
            win_rate=Decimal("0.65"),      # 65% win rate
            avg_trade_return=Decimal("125.50"),
            total_trades=25,
            winning_trades=16,
            losing_trades=9
        )

        assert metric.total_return == Decimal("0.15")
        assert metric.sharpe == Decimal("1.25")
        assert metric.max_drawdown == Decimal("0.08")
        assert metric.win_rate == Decimal("0.65")
        assert metric.total_trades == 25
        assert metric.winning_trades == 16
        assert metric.losing_trades == 9

    def test_metric_calculations(self):
        """Test metric calculations and validations."""
        from uuid import uuid4

        metric = Metric(
            backtest_id=uuid4(),
            total_return=Decimal("0.20"),
            sharpe=Decimal("1.5"),
            max_drawdown=Decimal("0.10"),
            win_rate=Decimal("0.60"),
            avg_trade_return=Decimal("200.00"),
            total_trades=30,
            winning_trades=18,
            losing_trades=12
        )

        # Validate win rate calculation
        calculated_win_rate = metric.winning_trades / metric.total_trades
        assert abs(float(calculated_win_rate) - float(metric.win_rate)) < 0.01

        # Validate total trades
        assert metric.winning_trades + metric.losing_trades == metric.total_trades


class TestModelRelationships:
    """Test model relationships and constraints."""

    @pytest.mark.asyncio
    async def test_symbol_price_relationship(self, test_session):
        """Test Symbol-Price relationship."""
        # Create symbol
        symbol = Symbol(
            ticker="REL",
            name="Relationship Test",
            exchange="NYSE",
            currency="USD"
        )
        test_session.add(symbol)
        await test_session.commit()

        # Create prices for the symbol
        prices = [
            Price(
                symbol_id=symbol.id,
                date=datetime(2024, 1, i),
                open=Decimal(f"{100 + i}.00"),
                high=Decimal(f"{105 + i}.00"),
                low=Decimal(f"{95 + i}.00"),
                close=Decimal(f"{102 + i}.00"),
                volume=1000000 + i * 1000
            )
            for i in range(1, 4)  # 3 price records
        ]

        test_session.add_all(prices)
        await test_session.commit()

        # Test relationship access
        await test_session.refresh(symbol)
        assert len(symbol.prices) == 3

        for i, price in enumerate(symbol.prices, 1):
            assert price.symbol_id == symbol.id
            assert price.open == Decimal(f"{100 + i}.00")

    @pytest.mark.asyncio
    async def test_backtest_trade_relationship(self, test_session):
        """Test Backtest-Trade relationship."""
        # Create backtest
        backtest = Backtest(
            ticker="TRADE",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 3, 31),
            strategy_type=StrategyType.SMA_CROSS,
            strategy_params_json={"fast": 10, "slow": 20},
            initial_cash=Decimal("100000.00"),
            commission=Decimal("0.001"),
            status=BacktestStatus.COMPLETED
        )
        test_session.add(backtest)
        await test_session.commit()

        # Create trades for the backtest
        trades = [
            Trade(
                backtest_id=backtest.id,
                date=datetime(2024, 1, 10),
                side="buy",
                price=Decimal("100.00"),
                size=100,
                commission=Decimal("0.10"),
                pnl=None
            ),
            Trade(
                backtest_id=backtest.id,
                date=datetime(2024, 1, 20),
                side="sell",
                price=Decimal("110.00"),
                size=100,
                commission=Decimal("0.11"),
                pnl=Decimal("990.79")  # 1000 - 0.10 - 0.11
            )
        ]

        test_session.add_all(trades)
        await test_session.commit()

        # Test relationship access
        await test_session.refresh(backtest)
        assert len(backtest.trades) == 2

        buy_trade = next(t for t in backtest.trades if t.side == "buy")
        sell_trade = next(t for t in backtest.trades if t.side == "sell")

        assert buy_trade.pnl is None
        assert sell_trade.pnl == Decimal("990.79")


class TestModelValidation:
    """Test model field validation and constraints."""

    def test_decimal_precision(self):
        """Test decimal field precision handling."""
        from uuid import uuid4

        # Test price precision
        price = Price(
            symbol_id=uuid4(),
            date=datetime(2024, 1, 1),
            open=Decimal("100.1234"),  # 4 decimal places
            high=Decimal("105.5678"),
            low=Decimal("95.9876"),
            close=Decimal("102.4321"),
            volume=1000000
        )

        # Values should maintain precision
        assert price.open == Decimal("100.1234")
        assert price.high == Decimal("105.5678")

    def test_enum_validation(self):
        """Test enum field validation."""
        # Valid enum values should work
        backtest = Backtest(
            ticker="ENUM",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 6, 30),
            strategy_type=StrategyType.MOMENTUM,
            status=BacktestStatus.RUNNING
        )

        assert backtest.strategy_type == StrategyType.MOMENTUM
        assert backtest.status == BacktestStatus.RUNNING

    def test_date_validation(self):
        """Test date field validation and logic."""
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 6, 30)

        backtest = Backtest(
            ticker="DATE",
            start_date=start_date,
            end_date=end_date,
            strategy_type=StrategyType.TREND_FOLLOWING,
            status=BacktestStatus.PENDING
        )

        # Test date logic
        assert backtest.start_date < backtest.end_date
        assert (backtest.end_date - backtest.start_date).days > 0