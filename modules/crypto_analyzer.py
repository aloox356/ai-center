"""
Crypto Analyzer Module
Simple cryptocurrency analysis
"""

import json
import os
import sys
from datetime import datetime
from typing import Dict, List, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class CryptoAnalyzer:
    """Simple cryptocurrency analyzer"""
    
    def __init__(self):
        self.data_path = config.CRYPTO_DATA_PATH
        self.indicators_path = config.CRYPTO_INDICATORS_PATH
        
        # Create directories
        os.makedirs(self.data_path, exist_ok=True)
        os.makedirs(self.indicators_path, exist_ok=True)
    
    def get_market_summary(self) -> str:
        """Get simple market summary"""
        
        # This is a simplified version - in real app you'd fetch from API
        summary = """📊 **Crypto Market Summary**

🟢 **Bitcoin (BTC):** $51,234 (+2.3%)
• RSI: 58 (Neutral)
• Support: $49,500
• Resistance: $52,000

🔵 **Ethereum (ETH):** $2,890 (+1.8%)
• RSI: 52 (Neutral)
• Support: $2,750
• Resistance: $2,950

🟡 **Binance Coin (BNB):** $345 (-0.5%)
• RSI: 45 (Neutral)
• Support: $330
• Resistance: $360

---
*Data for demonstration purposes only*
"""
        return summary
    
    def get_btc_analysis(self) -> str:
        """Get Bitcoin analysis"""
        return """🚀 **Bitcoin (BTC) Analysis**

💰 **Price:** $51,234
📊 **24h Change:** +2.3%
📈 **7d Change:** +5.7%

**Technical Indicators:**
• RSI (14): 58 - Neutral
• MACD: Bullish
• Volume: Above average

**Key Levels:**
• Support: $49,500
• Resistance: $52,000
• Next target: $53,500

**Summary:** Bitcoin showing strength, holding above $50k."""
    
    def get_eth_analysis(self) -> str:
        """Get Ethereum analysis"""
        return """💎 **Ethereum (ETH) Analysis**

💰 **Price:** $2,890
📊 **24h Change:** +1.8%
📈 **7d Change:** +4.2%

**Technical Indicators:**
• RSI (14): 52 - Neutral
• MACD: Slightly bullish
• Volume: Normal

**Key Levels:**
• Support: $2,750
• Resistance: $2,950
• Next target: $3,100

**Summary:** ETH consolidating, waiting for breakout."""
    
    def get_rsi(self, symbol: str) -> str:
        """Get RSI for specific symbol"""
        symbol = symbol.upper()
        
        rsi_data = {
            'BTC': 58,
            'ETH': 52,
            'BNB': 45,
            'SOL': 62,
            'ADA': 38
        }
        
        if symbol in rsi_data:
            rsi = rsi_data[symbol]
            if rsi >= 70:
                signal = "🔴 OVERBOUGHT"
            elif rsi <= 30:
                signal = "🟢 OVERSOLD"
            else:
                signal = "⚪ NEUTRAL"
            
            return f"""📊 **RSI Analysis - {symbol}**

**RSI (14):** {rsi}
**Signal:** {signal}

**Interpretation:**
• RSI > 70: Overbought - possible correction
• RSI < 30: Oversold - possible bounce
• RSI 30-70: Neutral zone"""
        else:
            return f"❌ Symbol {symbol} not supported. Try: BTC, ETH, BNB, SOL, ADA"


# Async functions for Telegram bot
async def scan_and_analyze_crypto():
    """Main function for crypto analysis"""
    analyzer = CryptoAnalyzer()
    return analyzer.get_market_summary()

async def get_btc_analysis():
    """Get BTC analysis"""
    analyzer = CryptoAnalyzer()
    return analyzer.get_btc_analysis()

async def get_eth_analysis():
    """Get ETH analysis"""
    analyzer = CryptoAnalyzer()
    return analyzer.get_eth_analysis()

async def get_rsi_analysis(symbol: str):
    """Get RSI analysis"""
    analyzer = CryptoAnalyzer()
    return analyzer.get_rsi(symbol)