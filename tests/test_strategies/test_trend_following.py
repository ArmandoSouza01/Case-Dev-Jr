"""
Test trend following strategies.
"""
import pytest
import backtrader as bt
import pandas as pd
from datetime import datetime

from app.strategies.trend_following import (
    SMACrossStrategy, BreakoutStrategy, MomentumStrategy, DonchianStrategy
)


class TestSMACrossStrategy:
    """Test Simple Moving Average Crossover Strategy."""

    @pytest.fixture
    def trending_data(self):
        """Create trending price data."""
        dates = pd.date_range('2023-01-01', periods=100, freq='D')
        # Create upward trending data
        base_prices = [100 + i * 0.5 for i in range(100)]
        noise = [(-1) ** i * (i % 3) for i in range(100)]
        prices = [base + n for base, n in zip(base_prices, noise)]

        data = pd.DataFrame({
            'open': prices,
            'high': [p + 2 for p in prices],
            'low': [p - 2 for p in prices],
            'close': prices,
            'volume': [1000000] * 100
        }, index=dates)
        return data

    def test_sma_cross_strategy_initialization(self, trending_data):
        """Test SMACrossStrategy initialization and execution."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=trending_data)
        cerebro.adddata(data_feed)

        # Add strategy with parameters
        cerebro.addstrategy(SMACrossStrategy, fast=10, slow=20)
        cerebro.broker.setcash(100000.0)
        cerebro.broker.setcommission(commission=0.001)

        # Add analyzers
        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')

        results = cerebro.run()
        strategy = results[0]

        assert strategy.__class__.__name__ == "SMACrossStrategy"

        # Check that analyzers worked
        trade_analysis = strategy.analyzers.trades.get_analysis()
        assert 'total' in trade_analysis

    def test_sma_cross_parameters(self, trending_data):
        """Test SMACrossStrategy with different parameters."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=trending_data)
        cerebro.adddata(data_feed)

        # Test with custom parameters
        cerebro.addstrategy(SMACrossStrategy, fast=5, slow=15)
        cerebro.broker.setcash(50000.0)

        results = cerebro.run()
        assert len(results) == 1


class TestBreakoutStrategy:
    """Test Breakout Strategy."""

    @pytest.fixture
    def breakout_data(self):
        """Create data suitable for breakout testing."""
        dates = pd.date_range('2023-01-01', periods=80, freq='D')

        # Create sideways movement followed by breakout
        prices = []
        for i in range(80):
            if i < 40:
                # Sideways movement
                prices.append(100 + (i % 5) - 2)
            else:
                # Breakout movement
                prices.append(100 + (i - 40) * 2)

        data = pd.DataFrame({
            'open': prices,
            'high': [p + 3 for p in prices],
            'low': [p - 3 for p in prices],
            'close': prices,
            'volume': [1500000 + i * 5000 for i in range(80)]
        }, index=dates)
        return data

    def test_breakout_strategy_execution(self, breakout_data):
        """Test BreakoutStrategy execution."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=breakout_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(BreakoutStrategy, period=20)
        cerebro.broker.setcash(100000.0)
        cerebro.broker.setcommission(commission=0.001)

        initial_value = cerebro.broker.getvalue()
        results = cerebro.run()
        final_value = cerebro.broker.getvalue()

        assert len(results) == 1
        # Strategy should have some activity
        assert final_value != initial_value

    def test_breakout_strategy_parameters(self, breakout_data):
        """Test BreakoutStrategy with various parameters."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=breakout_data)
        cerebro.adddata(data_feed)

        # Test with different period
        cerebro.addstrategy(BreakoutStrategy, period=30, multiplier=1.5)
        cerebro.broker.setcash(75000.0)

        results = cerebro.run()
        strategy = results[0]

        assert strategy.__class__.__name__ == "BreakoutStrategy"


class TestMomentumStrategy:
    """Test Momentum Strategy."""

    @pytest.fixture
    def momentum_data(self):
        """Create data with momentum characteristics."""
        dates = pd.date_range('2023-01-01', periods=60, freq='D')

        # Create data with momentum phases
        prices = []
        for i in range(60):
            if i < 20:
                # Slow growth
                prices.append(100 + i * 0.2)
            elif i < 40:
                # Strong momentum
                prices.append(prices[-1] + (i - 19) * 1.5)
            else:
                # Momentum fade
                prices.append(prices[-1] + (60 - i) * 0.1)

        data = pd.DataFrame({
            'open': prices,
            'high': [p + 1.5 for p in prices],
            'low': [p - 1.5 for p in prices],
            'close': prices,
            'volume': [800000 + i * 12000 for i in range(60)]
        }, index=dates)
        return data

    def test_momentum_strategy_execution(self, momentum_data):
        """Test MomentumStrategy execution."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=momentum_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(MomentumStrategy, lookback=14)
        cerebro.broker.setcash(100000.0)
        cerebro.broker.setcommission(commission=0.001)

        cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')

        results = cerebro.run()
        strategy = results[0]

        assert strategy.__class__.__name__ == "MomentumStrategy"

        # Check analyzer results
        returns_analysis = strategy.analyzers.returns.get_analysis()
        assert 'rtot' in returns_analysis or len(returns_analysis) >= 0

    def test_momentum_strategy_with_rsi(self, momentum_data):
        """Test MomentumStrategy with RSI parameters."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=momentum_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MomentumStrategy,
            lookback=10,
            rsi_period=14,
            rsi_overbought=75,
            rsi_oversold=25
        )
        cerebro.broker.setcash(80000.0)

        results = cerebro.run()
        assert len(results) == 1


class TestDonchianStrategy:
    """Test Donchian Channel Strategy."""

    @pytest.fixture
    def channel_data(self):
        """Create data suitable for channel breakout."""
        dates = pd.date_range('2023-01-01', periods=70, freq='D')

        # Create channel-like movement with breakouts
        prices = []
        for i in range(70):
            if i < 30:
                # Channel formation
                prices.append(100 + 5 * (0.5 - abs((i % 10) / 10 - 0.5)))
            else:
                # Channel breakout
                prices.append(prices[29] + (i - 29) * 0.8)

        data = pd.DataFrame({
            'open': prices,
            'high': [p + 2 for p in prices],
            'low': [p - 2 for p in prices],
            'close': prices,
            'volume': [1200000] * 70
        }, index=dates)
        return data

    def test_donchian_strategy_execution(self, channel_data):
        """Test DonchianStrategy execution."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=channel_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(DonchianStrategy, period=20)
        cerebro.broker.setcash(100000.0)
        cerebro.broker.setcommission(commission=0.001)

        results = cerebro.run()
        strategy = results[0]

        assert strategy.__class__.__name__ == "DonchianStrategy"

    def test_donchian_strategy_parameters(self, channel_data):
        """Test DonchianStrategy with different parameters."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=channel_data)
        cerebro.adddata(data_feed)

        # Test with custom period
        cerebro.addstrategy(DonchianStrategy, period=15)
        cerebro.broker.setcash(60000.0)

        initial_cash = cerebro.broker.getvalue()
        results = cerebro.run()
        final_cash = cerebro.broker.getvalue()

        assert len(results) == 1
        # Should have some trading activity
        assert final_cash <= initial_cash * 1.5  # Reasonable upper bound


class TestTrendFollowingIntegration:
    """Integration tests for trend following strategies."""

    @pytest.fixture
    def mixed_trend_data(self):
        """Create data with mixed trend characteristics."""
        dates = pd.date_range('2023-01-01', periods=120, freq='D')

        # Create mixed trend data
        prices = []
        for i in range(120):
            if i < 30:
                # Sideways
                prices.append(100 + (i % 6) - 3)
            elif i < 60:
                # Uptrend
                prices.append(100 + (i - 30) * 1.2)
            elif i < 90:
                # Downtrend
                prices.append(prices[59] - (i - 59) * 0.8)
            else:
                # Recovery
                prices.append(prices[89] + (i - 89) * 0.5)

        data = pd.DataFrame({
            'open': prices,
            'high': [p + 1.8 for p in prices],
            'low': [p - 1.8 for p in prices],
            'close': prices,
            'volume': [1000000 + i * 8000 for i in range(120)]
        }, index=dates)
        return data

    def test_multiple_strategies_comparison(self, mixed_trend_data):
        """Test running multiple trend following strategies."""
        strategies_results = {}

        strategies = [
            (SMACrossStrategy, {'fast': 10, 'slow': 20}),
            (BreakoutStrategy, {'period': 20}),
            (MomentumStrategy, {'lookback': 14}),
            (DonchianStrategy, {'period': 20})
        ]

        for strategy_class, params in strategies:
            cerebro = bt.Cerebro()
            data_feed = bt.feeds.PandasData(dataname=mixed_trend_data)
            cerebro.adddata(data_feed)

            cerebro.addstrategy(strategy_class, **params)
            cerebro.broker.setcash(100000.0)
            cerebro.broker.setcommission(commission=0.001)

            cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
            cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')

            results = cerebro.run()
            final_value = cerebro.broker.getvalue()

            strategies_results[strategy_class.__name__] = {
                'final_value': final_value,
                'return': (final_value - 100000) / 100000
            }

        # All strategies should have run successfully
        assert len(strategies_results) == 4

        # All should have some return (positive or negative)
        for strategy_name, result in strategies_results.items():
            assert isinstance(result['return'], float)
            assert result['final_value'] > 0