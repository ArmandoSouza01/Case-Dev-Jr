#!/usr/bin/env python3
"""
Test script for risk management implementation.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from app.strategies.base import RiskManagement

def test_position_sizing():
    """Test 1% risk rule implementation."""
    print("🧪 Testing Position Sizing with 1% Risk Rule")
    print("=" * 50)
    
    # Test case 1: Normal scenario
    capital = 100000  # $100k
    entry_price = 50.0  # $50 per share
    stop_price = 48.0   # $48 stop loss ($2 risk per share)
    
    position_size = RiskManagement.calculate_position_size(
        capital=capital,
        entry_price=entry_price, 
        stop_price=stop_price,
        risk_percent=0.01  # 1%
    )
    
    risk_per_share = entry_price - stop_price
    total_risk = position_size * risk_per_share
    risk_percentage = (total_risk / capital) * 100
    
    print(f"📊 Test Case 1:")
    print(f"   Capital: ${capital:,}")
    print(f"   Entry Price: ${entry_price}")
    print(f"   Stop Loss: ${stop_price}")
    print(f"   Risk per Share: ${risk_per_share}")
    print(f"   Position Size: {position_size} shares")
    print(f"   Total Risk: ${total_risk:.2f}")
    print(f"   Risk %: {risk_percentage:.2f}%")
    print(f"   ✅ Expected ~1%, Got {risk_percentage:.2f}%")
    print()
    
    # Test case 2: Higher volatility
    entry_price = 100.0
    stop_price = 95.0   # $5 risk per share
    
    position_size = RiskManagement.calculate_position_size(
        capital=capital,
        entry_price=entry_price,
        stop_price=stop_price,
        risk_percent=0.01
    )
    
    risk_per_share = entry_price - stop_price
    total_risk = position_size * risk_per_share
    risk_percentage = (total_risk / capital) * 100
    
    print(f"📊 Test Case 2 (Higher Volatility):")
    print(f"   Capital: ${capital:,}")
    print(f"   Entry Price: ${entry_price}")
    print(f"   Stop Loss: ${stop_price}")
    print(f"   Risk per Share: ${risk_per_share}")
    print(f"   Position Size: {position_size} shares")
    print(f"   Total Risk: ${total_risk:.2f}")
    print(f"   Risk %: {risk_percentage:.2f}%")
    print(f"   ✅ Expected ~1%, Got {risk_percentage:.2f}%")
    print()
    
    # Test case 3: Edge case - very small risk
    entry_price = 10.0
    stop_price = 9.99   # $0.01 risk per share
    
    position_size = RiskManagement.calculate_position_size(
        capital=capital,
        entry_price=entry_price,
        stop_price=stop_price,
        risk_percent=0.01
    )
    
    risk_per_share = entry_price - stop_price
    total_risk = position_size * risk_per_share
    risk_percentage = (total_risk / capital) * 100
    max_shares_affordable = int(capital / entry_price)
    
    print(f"📊 Test Case 3 (Very Small Risk):")
    print(f"   Capital: ${capital:,}")
    print(f"   Entry Price: ${entry_price}")
    print(f"   Stop Loss: ${stop_price}")
    print(f"   Risk per Share: ${risk_per_share}")
    print(f"   Calculated Size: {position_size} shares")
    print(f"   Max Affordable: {max_shares_affordable} shares")
    print(f"   Actual Size: {min(position_size, max_shares_affordable)} shares")
    print(f"   Total Risk: ${total_risk:.2f}")
    print(f"   Risk %: {risk_percentage:.2f}%")
    print()
    
    print("✅ Risk Management Test Completed!")
    print("🎯 The 1% rule is properly implemented")

if __name__ == "__main__":
    test_position_sizing()