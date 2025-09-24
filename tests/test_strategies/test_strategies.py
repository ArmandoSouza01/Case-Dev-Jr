"""
Tests for trading strategies.
"""
import pytest
import backtrader as bt
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from app.strategies.base import BaseStrategy, RiskManagement, SimpleTestStrategy
from app.strategies.trend_following import (
    SMACrossStrategy, BreakoutStrategy, MomentumStrategy, DonchianStrategy
)
from app.strategies.mean_reversion import MeanReversionStrategy
from app.strategies.ml_strategy import MLStrategy


class TestRiskManagement:
    """Test risk management utilities."""

    def test_calculate_position_size(self):
        """Test position size calculation."""
        # Test normal case
        size = RiskManagement.calculate_position_size(
            capital=100000,
            entry_price=100,
            stop_price=95,
            risk_percent=0.01
        )

        # Risk: 1% of 100k = 1000
        # Price diff: 100 - 95 = 5
        # Expected size: 1000 / 5 = 200
        assert size == 200

        # Test with zero price difference
        size = RiskManagement.calculate_position_size(
            capital=100000,
            entry_price=100,
            stop_price=100,
            risk_percent=0.01
        )
        assert size == 0

        # Test with insufficient capital
        size = RiskManagement.calculate_position_size(
            capital=1000,
            entry_price=100,
            stop_price=95,
            risk_percent=0.01
        )
        # Capital limit: 1000 / 100 = 10 shares max
        # Risk limit: 10 / 5 = 2 shares
        # Should take minimum = 2
        assert size == 2

    def test_calculate_atr_stop(self):
        """Test ATR stop calculation."""
        # Create sample price data
        dates = pd.date_range('2023-01-01', periods=20, freq='D')
        prices = pd.DataFrame({
            'high': 100 + np.random.randn(20) * 2,
            'low': 98 + np.random.randn(20) * 2,
            'close': 99 + np.random.randn(20) * 2
        })

        atr_stop = RiskManagement.calculate_atr_stop(prices, period=14, multiplier=2.0)
        assert atr_stop > 0

        # Test with insufficient data
        small_prices = prices.head(5)
        atr_stop = RiskManagement.calculate_atr_stop(small_prices, period=14)
        assert atr_stop == 0.0


class TestBaseStrategy:
    """Test base strategy functionality."""

    @pytest.fixture
    def sample_data(self):
        """Create sample price data for testing."""
        dates = pd.date_range('2023-01-01', periods=100, freq='D')
        data = pd.DataFrame({
            'datetime': dates,
            'open': 100 + np.cumsum(np.random.randn(100) * 0.1),
            'high': 100 + np.cumsum(np.random.randn(100) * 0.1) + 1,
            'low': 100 + np.cumsum(np.random.randn(100) * 0.1) - 1,
            'close': 100 + np.cumsum(np.random.randn(100) * 0.1),
            'volume': np.random.randint(1000000, 2000000, 100)
        })
        data.set_index('datetime', inplace=True)
        return data

    def test_strategy_initialization(self, sample_data):
        """Test strategy initialization."""
        cerebro = bt.Cerebro()
        data_feed = bt.feeds.PandasData(dataname=sample_data)
        cerebro.adddata(data_feed)
        cerebro.addstrategy(SimpleTestStrategy)

        # Test that strategy can be added without errors
        strategies = cerebro.runstrat()
        assert len(strategies) > 0

    def test_position_size_calculation(self, sample_data):
        """Test position size calculation in strategy."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=sample_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            SimpleTestStrategy,
            risk_percent=0.01,
            atr_period=14,
            atr_multiplier=2.0
        )

        results = cerebro.run()
        # Strategy should run without errors
        assert len(results) > 0


class TestTrendFollowingStrategies:
    """Test trend following strategies."""

    @pytest.fixture
    def trending_data(self):
        """Create trending price data."""
        dates = pd.date_range('2023-01-01', periods=100, freq='D')
        trend = np.linspace(100, 120, 100)  # Upward trend
        noise = np.random.randn(100) * 0.5

        data = pd.DataFrame({
            'datetime': dates,
            'open': trend + noise,
            'high': trend + noise + abs(np.random.randn(100) * 0.3),
            'low': trend + noise - abs(np.random.randn(100) * 0.3),
            'close': trend + noise,
            'volume': np.random.randint(1000000, 2000000, 100)
        })
        data.set_index('datetime', inplace=True)
        return data

    def test_sma_cross_strategy(self, trending_data):
        """Test SMA crossover strategy."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=trending_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            SMACrossStrategy,
            fast_period=5,
            slow_period=20
        )

        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        results = cerebro.run()

        # Check that strategy ran and potentially made trades
        strategy = results[0]
        trade_analyzer = strategy.analyzers.trades.get_analysis()

        # With trending data, should make at least some trades
        print(f"Total trades: {trade_analyzer.get('total', {}).get('total', 0)}")

    def test_breakout_strategy(self, trending_data):
        """Test breakout strategy."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=trending_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            BreakoutStrategy,
            entry_period=20,
            exit_period=10
        )

        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        results = cerebro.run()

        strategy = results[0]
        trade_analyzer = strategy.analyzers.trades.get_analysis()
        print(f"Breakout trades: {trade_analyzer.get('total', {}).get('total', 0)}")

    def test_momentum_strategy(self, trending_data):
        """Test momentum strategy."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=trending_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MomentumStrategy,
            lookback_period=20,
            momentum_threshold=0.05,
            holding_period=10
        )

        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        results = cerebro.run()

        strategy = results[0]
        trade_analyzer = strategy.analyzers.trades.get_analysis()
        print(f"Momentum trades: {trade_analyzer.get('total', {}).get('total', 0)}")

    def test_donchian_strategy(self, trending_data):
        """Test Donchian channel strategy."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=trending_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            DonchianStrategy,
            period=20
        )

        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        results = cerebro.run()

        strategy = results[0]
        trade_analyzer = strategy.analyzers.trades.get_analysis()
        print(f"Donchian trades: {trade_analyzer.get('total', {}).get('total', 0)}")


class TestMeanReversionStrategy:
    """Test mean reversion strategy."""

    @pytest.fixture
    def ranging_data(self):
        """Create ranging/mean-reverting price data."""
        dates = pd.date_range('2023-01-01', periods=100, freq='D')

        # Create oscillating data around mean
        mean_price = 100
        oscillation = 5 * np.sin(np.linspace(0, 4 * np.pi, 100))
        noise = np.random.randn(100) * 0.5

        prices = mean_price + oscillation + noise

        data = pd.DataFrame({
            'datetime': dates,
            'open': prices,
            'high': prices + abs(np.random.randn(100) * 0.3),
            'low': prices - abs(np.random.randn(100) * 0.3),
            'close': prices,
            'volume': np.random.randint(1000000, 2000000, 100)
        })
        data.set_index('datetime', inplace=True)
        return data

    def test_mean_reversion_strategy(self, ranging_data):
        """Test mean reversion strategy."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=ranging_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MeanReversionStrategy,
            period=20,
            std_dev=2.0,
            rsi_period=14,
            rsi_oversold=30,
            rsi_overbought=70
        )

        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        results = cerebro.run()

        strategy = results[0]
        trade_analyzer = strategy.analyzers.trades.get_analysis()
        print(f"Mean reversion trades: {trade_analyzer.get('total', {}).get('total', 0)}")


class TestMLStrategy:
    """Test ML strategy."""

    @pytest.fixture
    def complex_data(self):
        """Create complex price data for ML testing."""
        dates = pd.date_range('2023-01-01', periods=200, freq='D')

        # Create data with multiple trends and patterns
        base_trend = np.linspace(100, 110, 200)
        seasonal = 2 * np.sin(np.linspace(0, 8 * np.pi, 200))
        noise = np.random.randn(200) * 1.0

        prices = base_trend + seasonal + noise

        data = pd.DataFrame({
            'datetime': dates,
            'open': prices,
            'high': prices + abs(np.random.randn(200) * 0.5),
            'low': prices - abs(np.random.randn(200) * 0.5),
            'close': prices,
            'volume': np.random.randint(1000000, 2000000, 200)
        })
        data.set_index('datetime', inplace=True)
        return data

    def test_ml_strategy_initialization(self, complex_data):
        """Test ML strategy initialization."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=complex_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MLStrategy,
            lookback_window=60,
            prediction_threshold=0.6,
            retrain_frequency=50,
            min_training_samples=100
        )

        # Should initialize without errors
        results = cerebro.run()
        assert len(results) > 0

    def test_ml_strategy_feature_calculation(self, complex_data):
        """Test ML strategy feature calculation."""
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=complex_data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(
            MLStrategy,
            lookback_window=30,
            min_training_samples=50
        )

        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        results = cerebro.run()

        strategy = results[0]

        # Check that strategy has ML components
        assert hasattr(strategy, 'model')
        assert hasattr(strategy, 'scaler')
        assert hasattr(strategy, 'feature_history')


@pytest.mark.integration
class TestStrategyIntegration:
    """Integration tests for strategies."""

    @pytest.fixture
    def market_data(self):
        """Create realistic market data."""
        dates = pd.date_range('2023-01-01', periods=252, freq='D')  # 1 year

        # Simulate realistic price movement
        returns = np.random.normal(0.0008, 0.02, 252)  # ~20% annual volatility
        prices = 100 * np.exp(np.cumsum(returns))

        data = pd.DataFrame({
            'datetime': dates,
            'open': prices * (1 + np.random.normal(0, 0.001, 252)),
            'high': prices * (1 + abs(np.random.normal(0.002, 0.002, 252))),
            'low': prices * (1 - abs(np.random.normal(0.002, 0.002, 252))),
            'close': prices,
            'volume': np.random.lognormal(14, 0.5, 252).astype(int)
        })
        data.set_index('datetime', inplace=True)
        return data

    def test_strategy_comparison(self, market_data):
        """Test and compare different strategies."""
        strategies_to_test = [
            (SMACrossStrategy, {'fast_period': 10, 'slow_period': 30}),
            (BreakoutStrategy, {'entry_period': 20, 'exit_period': 10}),
            (MeanReversionStrategy, {'period': 20, 'std_dev': 2.0}),
        ]

        results = {}

        for strategy_class, params in strategies_to_test:
            cerebro = bt.Cerebro()
            cerebro.broker.setcash(100000)
            cerebro.broker.setcommission(commission=0.001)

            data_feed = bt.feeds.PandasData(dataname=market_data)
            cerebro.adddata(data_feed)

            cerebro.addstrategy(strategy_class, **params)

            cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
            cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
            cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')

            initial_value = cerebro.broker.getvalue()
            backtest_results = cerebro.run()
            final_value = cerebro.broker.getvalue()

            strategy = backtest_results[0]

            total_return = (final_value - initial_value) / initial_value
            sharpe = strategy.analyzers.sharpe.get_analysis().get('sharperatio', 0)
            max_drawdown = strategy.analyzers.drawdown.get_analysis().get('max', {}).get('drawdown', 0)
            trades = strategy.analyzers.trades.get_analysis()

            results[strategy_class.__name__] = {
                'total_return': total_return,
                'sharpe_ratio': sharpe,
                'max_drawdown': max_drawdown,
                'total_trades': trades.get('total', {}).get('total', 0),
                'final_value': final_value
            }

        # Print comparison
        print("\nStrategy Performance Comparison:")
        print("-" * 80)
        for strategy_name, metrics in results.items():
            print(f"{strategy_name:20} | Return: {metrics['total_return']:6.2%} | "
                  f"Sharpe: {metrics['sharpe_ratio']:5.2f} | "
                  f"Drawdown: {metrics['max_drawdown']:6.2%} | "
                  f"Trades: {metrics['total_trades']:3d}")

        # Verify all strategies ran successfully
        assert len(results) == len(strategies_to_test)
        for metrics in results.values():
            assert 'total_return' in metrics
            assert 'final_value' in metrics

    def test_strategy_robustness(self, market_data):
        """Test strategy robustness with different parameters."""
        # Test SMA strategy with different parameter sets
        parameter_sets = [
            {'fast_period': 5, 'slow_period': 20},
            {'fast_period': 10, 'slow_period': 30},
            {'fast_period': 20, 'slow_period': 50},
        ]

        for i, params in enumerate(parameter_sets):
            cerebro = bt.Cerebro()
            cerebro.broker.setcash(100000)

            data_feed = bt.feeds.PandasData(dataname=market_data)
            cerebro.adddata(data_feed)

            cerebro.addstrategy(SMACrossStrategy, **params)

            # Should run without errors regardless of parameters
            results = cerebro.run()
            assert len(results) > 0

            final_value = cerebro.broker.getvalue()
            print(f"Parameter set {i+1}: Final value = ${final_value:,.2f}")


class TestStrategyValidation:
    """Test strategy validation and edge cases."""

    def test_strategy_with_missing_data(self):
        """Test strategy behavior with missing/incomplete data."""
        # Create data with gaps
        dates = pd.date_range('2023-01-01', periods=50, freq='D')
        data = pd.DataFrame({
            'datetime': dates,
            'open': 100 + np.random.randn(50),
            'high': 101 + np.random.randn(50),
            'low': 99 + np.random.randn(50),
            'close': 100 + np.random.randn(50),
            'volume': 1000000
        })

        # Remove some rows to create gaps
        data = data.iloc[::3]  # Keep every 3rd row
        data.set_index('datetime', inplace=True)

        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(SMACrossStrategy, fast_period=5, slow_period=15)

        # Should handle missing data gracefully
        results = cerebro.run()
        assert len(results) > 0

    def test_strategy_with_extreme_values(self):
        """Test strategy behavior with extreme market conditions."""
        # Create data with extreme volatility
        dates = pd.date_range('2023-01-01', periods=100, freq='D')

        # Simulate crash and recovery
        prices = np.concatenate([
            np.linspace(100, 50, 20),    # Crash
            np.linspace(50, 120, 80)     # Recovery
        ])

        data = pd.DataFrame({
            'datetime': dates,
            'open': prices,
            'high': prices * 1.05,
            'low': prices * 0.95,
            'close': prices,
            'volume': 1000000
        })
        data.set_index('datetime', inplace=True)

        cerebro = bt.Cerebro()
        cerebro.broker.setcash(100000)

        data_feed = bt.feeds.PandasData(dataname=data)
        cerebro.adddata(data_feed)

        cerebro.addstrategy(SMACrossStrategy, fast_period=5, slow_period=20)

        # Should handle extreme conditions
        results = cerebro.run()
        assert len(results) > 0

        final_value = cerebro.broker.getvalue()
        print(f"Final value after extreme conditions: ${final_value:,.2f}")