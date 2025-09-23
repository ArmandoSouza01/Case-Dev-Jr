-- Initialize Trading Backtest Database
-- This script runs when the PostgreSQL container starts for the first time

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE backtest_status AS ENUM ('pending', 'running', 'completed', 'failed', 'cancelled');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE strategy_type AS ENUM ('trend_following', 'mean_reversion', 'momentum', 'ml_based', 'custom');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE data_frequency AS ENUM ('1min', '5min', '15min', '30min', '1h', '4h', '1d', '1w', '1m');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE order_type AS ENUM ('market', 'limit', 'stop', 'stop_limit');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE order_side AS ENUM ('buy', 'sell');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Create indexes for better performance
-- These will be created after tables are created by SQLAlchemy

-- Create functions for common operations
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create function to calculate returns
CREATE OR REPLACE FUNCTION calculate_return(start_value NUMERIC, end_value NUMERIC)
RETURNS NUMERIC AS $$
BEGIN
    IF start_value = 0 OR start_value IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN (end_value - start_value) / start_value;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Create function to calculate sharpe ratio
CREATE OR REPLACE FUNCTION calculate_sharpe_ratio(returns NUMERIC[], risk_free_rate NUMERIC DEFAULT 0.02)
RETURNS NUMERIC AS $$
DECLARE
    avg_return NUMERIC;
    std_return NUMERIC;
    excess_return NUMERIC;
BEGIN
    IF array_length(returns, 1) < 2 THEN
        RETURN NULL;
    END IF;
    
    SELECT AVG(r), STDDEV(r) INTO avg_return, std_return FROM unnest(returns) AS r;
    
    IF std_return = 0 OR std_return IS NULL THEN
        RETURN NULL;
    END IF;
    
    excess_return := avg_return - risk_free_rate;
    RETURN excess_return / std_return;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Create function to calculate maximum drawdown
CREATE OR REPLACE FUNCTION calculate_max_drawdown(value_array NUMERIC[])
RETURNS NUMERIC AS $$
DECLARE
    max_dd NUMERIC := 0;
    peak NUMERIC := 0;
    current_dd NUMERIC;
    val NUMERIC;
BEGIN
    IF array_length(value_array, 1) < 1 THEN
        RETURN NULL;
    END IF;

    FOREACH val IN ARRAY value_array
    LOOP
        IF val > peak THEN
            peak := val;
        END IF;
        
        current_dd := (peak - val) / peak;
        
        IF current_dd > max_dd THEN
            max_dd := current_dd;
        END IF;
    END LOOP;
    
    RETURN max_dd;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Create materialized view for performance metrics (will be created after tables exist)
-- This will be handled by the application

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE trading_backtest TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO postgres;

-- Create indexes that will be useful (these will be created after tables)
-- The application will handle index creation through migrations

-- Insert default configuration data (if needed)
-- This will be handled by the application initialization

-- Log successful initialization
DO $$
BEGIN
    RAISE NOTICE 'Trading Backtest Database initialized successfully';
END $$;
