# Database Schema Documentation

## Overview

The Trading Backtest API uses PostgreSQL as the primary database with SQLAlchemy ORM and Alembic for migrations. The database schema is designed to support comprehensive backtesting functionality with proper data modeling for financial instruments, historical data, trading strategies, and performance analytics.

## Database Schema

### Core Tables

#### 1. Symbols Table
Stores information about financial instruments (stocks, ETFs, forex, crypto, etc.).

**Key Fields:**
- `ticker`: Symbol identifier (e.g., "AAPL")
- `name`: Full name of the instrument
- `symbol_type`: Type of instrument (stock, etf, forex, crypto, etc.)
- `exchange`: Trading exchange
- `currency`: Trading currency
- `sector`, `industry`: Classification information
- `is_active`: Whether the symbol is actively traded
- `data_sources`: Available data sources (JSON)

#### 2. Prices Table
Stores OHLCV (Open, High, Low, Close, Volume) price data.

**Key Fields:**
- `symbol_id`: Foreign key to symbols table
- `timestamp`: Price data timestamp
- `frequency`: Data frequency (1min, 5min, 1h, 1d, etc.)
- `open_price`, `high_price`, `low_price`, `close_price`: OHLC prices
- `volume`: Trading volume
- `adjusted_close`: Adjusted closing price
- `dividend`, `split_ratio`: Corporate actions
- `data_source`: Source of the data
- `quality_score`: Data quality metric (0-1)

#### 3. Indicators Table
Stores calculated technical indicators.

**Key Fields:**
- `symbol_id`: Foreign key to symbols table
- `timestamp`: Indicator timestamp
- `frequency`: Data frequency
- `indicator_name`: Name of the indicator (e.g., "SMA", "RSI")
- `indicator_params`: Parameters used for calculation (JSON)
- `value`: Primary indicator value
- `values`: Multiple values for complex indicators (JSON)
- `calculation_method`: Method used for calculation

### Backtest Tables

#### 4. Backtests Table
Stores backtest configurations and results.

**Key Fields:**
- `name`: Backtest name
- `description`: Backtest description
- `status`: Current status (pending, running, completed, failed, cancelled)
- `strategy_name`: Name of the trading strategy
- `strategy_type`: Type of strategy (trend_following, mean_reversion, etc.)
- `strategy_config`: Strategy parameters (JSON)
- `symbols`: List of symbols to backtest (JSON)
- `start_date`, `end_date`: Backtest date range
- `initial_cash`: Starting capital
- `commission`: Commission rate
- Performance metrics: `total_return`, `sharpe_ratio`, `max_drawdown`, etc.

#### 5. Trades Table
Stores individual trades executed during backtests.

**Key Fields:**
- `backtest_id`: Foreign key to backtests table
- `trade_id`: Unique trade identifier within backtest
- `symbol`: Symbol traded
- `entry_date`, `entry_price`: Entry information
- `exit_date`, `exit_price`: Exit information
- `side`: Trade side (buy/sell)
- `quantity`: Quantity traded
- `status`: Trade status (open, closed, cancelled)
- `pnl`: Profit/Loss
- `commission_paid`: Commission paid
- `strategy_signal`: Signal that triggered the trade

#### 6. Daily Positions Table
Stores daily portfolio positions during backtests.

**Key Fields:**
- `backtest_id`: Foreign key to backtests table
- `date`: Position date
- `symbol`: Symbol
- `quantity`: Position quantity
- `market_value`: Market value of position
- `average_cost`: Average cost basis
- `unrealized_pnl`: Unrealized P&L
- `realized_pnl`: Realized P&L for the day
- `portfolio_weight`: Position weight in portfolio

#### 7. Metrics Table
Stores detailed performance metrics and analytics.

**Key Fields:**
- `backtest_id`: Foreign key to backtests table
- `metric_name`: Name of the metric
- `metric_category`: Category (performance, risk, etc.)
- `value`: Numeric value
- `value_text`: Text value
- `value_json`: Complex value (JSON)
- `calculation_date`: When calculated
- `period_start`, `period_end`: Period for the metric

### Job Management Tables

#### 8. Job Runs Table
Tracks background job executions (backtests, data sync, etc.).

**Key Fields:**
- `job_name`: Name of the job
- `job_type`: Type of job (backtest, data_sync, etc.)
- `job_id`: External job ID (Celery task ID)
- `status`: Job status (pending, running, completed, failed, etc.)
- `parameters`: Job parameters (JSON)
- `priority`: Job priority level
- `started_at`, `completed_at`: Execution timestamps
- `execution_time_seconds`: Total execution time
- `progress_percentage`: Job progress (0-100)
- `result`: Job result data (JSON)
- `error_message`: Error information if failed
- `retry_count`: Number of retry attempts

#### 9. Job Queues Table
Manages job queues and scheduling.

**Key Fields:**
- `queue_name`: Name of the job queue
- `max_concurrent_jobs`: Maximum concurrent jobs
- `priority_weight`: Queue priority weight
- `is_active`: Whether queue is active
- `total_jobs_processed`: Total jobs processed
- `current_job_count`: Current jobs in queue
- `health_status`: Queue health status

## Database Features

### Custom PostgreSQL Functions

The database includes several custom functions for financial calculations:

1. **calculate_return(start_value, end_value)**: Calculates return percentage
2. **calculate_sharpe_ratio(returns[], risk_free_rate)**: Calculates Sharpe ratio
3. **calculate_max_drawdown(values[])**: Calculates maximum drawdown
4. **update_updated_at_column()**: Trigger function for updating timestamps

### Indexes and Performance

The schema includes comprehensive indexing for optimal query performance:

- **Composite indexes** on frequently queried combinations
- **Time-based indexes** for efficient time-series queries
- **Foreign key indexes** for join performance
- **Partial indexes** on active/non-deleted records

### Data Integrity

Multiple constraints ensure data integrity:

- **Check constraints** for valid ranges and relationships
- **Unique constraints** to prevent duplicates
- **Foreign key constraints** for referential integrity
- **Not null constraints** for required fields

## Migrations

### Alembic Configuration

The project uses Alembic for database migrations with the following structure:

```
alembic/
├── env.py              # Alembic environment configuration
├── script.py.mako      # Migration template
└── versions/           # Migration files
    ├── 001_initial_migration.py
    ├── 002_remaining_tables.py
    └── 003_job_tables.py
```

### Migration Commands

Using Docker:
```bash
# Run migrations
make migrate

# Create new migration
make migrate-create MSG="Description of changes"

# Show migration history
make migrate-history

# Show current revision
make migrate-current

# Downgrade one revision
make migrate-downgrade
```

Using local Python:
```bash
# Run migrations
make migrate-local

# Create new migration
make migrate-create-local MSG="Description of changes"

# Check database connection
make migrate-check
```

### Migration Files

1. **001_initial_migration.py**: Creates core tables (symbols, prices, indicators, backtests)
2. **002_remaining_tables.py**: Creates backtest-related tables (trades, positions, metrics)
3. **003_job_tables.py**: Creates job management tables and triggers

## Data Types and Enums

### Custom Enums

- **BacktestStatus**: pending, running, completed, failed, cancelled
- **StrategyType**: trend_following, mean_reversion, momentum, ml_based, custom
- **OrderType**: market, limit, stop, stop_limit
- **OrderSide**: buy, sell
- **TradeStatus**: open, closed, cancelled
- **DataFrequency**: 1min, 5min, 15min, 30min, 1h, 4h, 1d, 1w, 1m
- **DataSource**: yahoo_finance, alpha_vantage, quandl, fred, manual, api
- **SymbolType**: stock, etf, forex, crypto, commodity, index, bond, option, future
- **JobStatus**: pending, running, completed, failed, cancelled, retrying
- **JobType**: backtest, data_sync, indicator_calculation, model_training, etc.
- **JobPriority**: low, normal, high, critical

### Precision and Scale

- **Prices**: Numeric(20, 8) for high precision
- **Volumes**: Numeric(20, 2) for large volumes
- **Percentages**: Numeric(10, 6) for precise calculations
- **Ratios**: Numeric(10, 6) for financial ratios

## Best Practices

### Data Modeling

1. **Normalization**: Proper normalization to reduce redundancy
2. **Soft Deletes**: Use `is_deleted` flag instead of hard deletes
3. **Audit Trail**: Track creation and modification timestamps
4. **Metadata**: Store additional information in JSON fields
5. **Constraints**: Use database constraints for data integrity

### Performance

1. **Indexing**: Create indexes on frequently queried columns
2. **Partitioning**: Consider partitioning large tables by date
3. **Archiving**: Archive old data to maintain performance
4. **Connection Pooling**: Use connection pooling for efficiency

### Security

1. **Permissions**: Use least privilege principle
2. **Encryption**: Encrypt sensitive data at rest
3. **Backup**: Regular backups with point-in-time recovery
4. **Monitoring**: Monitor database performance and health

## Troubleshooting

### Common Issues

1. **Migration Failures**: Check database connection and permissions
2. **Constraint Violations**: Review data integrity constraints
3. **Performance Issues**: Analyze query plans and indexes
4. **Connection Issues**: Check connection pool settings

### Monitoring

Monitor these key metrics:
- Connection pool usage
- Query performance
- Table sizes and growth
- Index usage
- Lock contention
- Backup status

## Future Enhancements

Planned improvements:
1. **Time-series optimization** for price data
2. **Materialized views** for complex analytics
3. **Partitioning** for large historical datasets
4. **Read replicas** for scaling read operations
5. **Data compression** for storage optimization
