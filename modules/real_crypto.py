"""
Real Cryptocurrency Data Module
Fetches live crypto prices from CoinGecko API
"""

import aiohttp
import asyncio
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)

class RealCryptoData:
    """Fetches real cryptocurrency data from CoinGecko"""
    
    def __init__(self):
        self.base_url = "https://api.coingecko.com/api/v3"
        # CoinGecko free tier: 10-50 calls/minute without API key [citation:8]
        
    async def _make_request(self, endpoint: str) -> Optional[Dict]:
        """Make async request to CoinGecko API"""
        url = f"{self.base_url}{endpoint}"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.error(f"CoinGecko API error: {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error fetching crypto data: {e}")
            return None
    
    async def get_btc_price(self) -> str:
        """Get current Bitcoin price"""
        data = await self._make_request("/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true")
        
        if data and 'bitcoin' in data:
            btc = data['bitcoin']
            price = btc.get('usd', 0)
            change = btc.get('usd_24h_change', 0)
            
            change_emoji = "🟢" if change >= 0 else "🔴"
            
            return f"""🚀 **Bitcoin (BTC) Real-Time Data**

💰 **Цена:** ${price:,.2f}
📊 **24h изменение:** {change_emoji} {change:+.2f}%

*Данные от CoinGecko* 🔗"""
        return "❌ Не удалось получить данные Bitcoin"
    
    async def get_eth_price(self) -> str:
        """Get current Ethereum price"""
        data = await self._make_request("/simple/price?ids=ethereum&vs_currencies=usd&include_24hr_change=true")
        
        if data and 'ethereum' in data:
            eth = data['ethereum']
            price = eth.get('usd', 0)
            change = eth.get('usd_24h_change', 0)
            
            change_emoji = "🟢" if change >= 0 else "🔴"
            
            return f"""💎 **Ethereum (ETH) Real-Time Data**

💰 **Цена:** ${price:,.2f}
📊 **24h изменение:** {change_emoji} {change:+.2f}%

*Данные от CoinGecko* 🔗"""
        return "❌ Не удалось получить данные Ethereum"
    
    async def get_market_summary(self) -> str:
        """Get market summary for top cryptocurrencies"""
        # Получаем топ-10 монет по рыночной капитализации
        data = await self._make_request("/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=10&page=1&sparkline=false&price_change_percentage=24h")
        
        if not data:
            return "❌ Не удалось получить данные рынка"
        
        summary = "📊 **Crypto Market Summary (Real-Time)**\n\n"
        
        for coin in data[:7]:  # Показываем топ-7
            name = coin.get('name', 'Unknown')
            symbol = coin.get('symbol', '').upper()
            price = coin.get('current_price', 0)
            change = coin.get('price_change_percentage_24h', 0)
            
            change_emoji = "🟢" if change >= 0 else "🔴"
            change_str = f"{change_emoji} {change:+.2f}%" if change else "⚪ 0.00%"
            
            summary += f"**{name} ({symbol})**\n"
            summary += f"💰 ${price:,.2f} | {change_str}\n\n"
        
        summary += "*Данные от CoinGecko* 🔗"
        return summary
    
    async def get_price(self, coin_id: str, currency: str = "usd") -> Optional[Dict]:
        """Generic method to get price for any coin"""
        data = await self._make_request(f"/simple/price?ids={coin_id}&vs_currencies={currency}&include_24hr_change=true")
        return data.get(coin_id) if data else None


# Глобальный экземпляр для использования в боте
real_crypto = RealCryptoData()