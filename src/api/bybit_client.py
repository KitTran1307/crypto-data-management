"""
Bybit API client for public endpoints.
Provides access to Bybit's public API for symbols and OHLC data.
"""

from typing import Dict, Any, Optional, List
from .base_client import BaseAPIClient
import logging


class BybitClient(BaseAPIClient):
    """Bybit exchange API client."""
    
    def __init__(self):
        """Initialize Bybit API client."""
        super().__init__(
            name="Bybit",
            base_url="https://api.bybit.com",
            rate_limit=10  # 10 requests per second for public endpoints
        )
        
        # Bybit specific mappings
        self.interval_mapping = {
            '1m': '1',
            '5m': '5',
            '15m': '15',
            '30m': '30',
            '1h': '60',
            '4h': '240',
            '1d': 'D',
            '1w': 'W'
        }
    
    def test_connection(self) -> bool:
        """Test connection to Bybit API."""
        try:
            response = self._make_request("/v5/market/time", retries=1)
            if response and 'result' in response:
                self.logger.info("Bybit connection test successful")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Bybit connection test failed: {str(e)}")
            return False
    
    def get_symbols(self, category: str = "spot") -> Optional[List[Dict[str, Any]]]:
        """
        Get trading symbols from Bybit.
        
        Args:
            category: Trading category ('spot' or 'linear' for perpetual futures)
            
        Returns:
            List of symbol information or None if failed
        """
        try:
            endpoint = "/v5/market/instruments-info"
            params = {"category": category}
            
            response = self._make_request(endpoint, params)
            
            if response and response.get('retCode') == 0:
                symbols = []
                for item in response.get('result', {}).get('list', []):
                    symbol_info = {
                        'symbol': item.get('symbol'),
                        'baseCoin': item.get('baseCoin'),
                        'quoteCoin': item.get('quoteCoin'),
                        'status': item.get('status'),
                        'category': category,
                        'exchange': self.name
                    }
                    symbols.append(symbol_info)
                
                self.logger.info(f"Retrieved {len(symbols)} {category} symbols from Bybit")
                return symbols
            else:
                self.logger.error(f"Failed to get Bybit symbols: {response}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting Bybit symbols: {str(e)}")
            return None
    
    def get_klines(self, symbol: str, interval: str, limit: int = 1000, 
                   start_time: Optional[int] = None, end_time: Optional[int] = None,
                   category: str = "spot") -> Optional[List[List]]:
        """
        Get OHLC kline data from Bybit.
        
        Args:
            symbol: Trading symbol (e.g., 'BTCUSDT')
            interval: Time interval ('1m', '5m', '15m', '30m', '1h', '4h', '1d', '1w')
            limit: Number of data points (max 1000)
            start_time: Start timestamp in milliseconds
            end_time: End timestamp in milliseconds
            category: Trading category ('spot' or 'linear')
            
        Returns:
            List of OHLC data or None if failed
            Format: [timestamp, open, high, low, close, volume]
        """
        try:
            # Convert interval to Bybit format
            bybit_interval = self.interval_mapping.get(interval)
            if not bybit_interval:
                self.logger.error(f"Unsupported interval: {interval}")
                return None
            
            endpoint = "/v5/market/kline"
            params = {
                'category': category,
                'symbol': symbol,
                'interval': bybit_interval,
                'limit': min(limit, 1000)  # Bybit max is 1000
            }
            
            if start_time:
                params['start'] = start_time
            if end_time:
                params['end'] = end_time
            
            response = self._make_request(endpoint, params)
            
            if response and response.get('retCode') == 0:
                klines = []
                for item in response.get('result', {}).get('list', []):
                    # Bybit returns: [timestamp, open, high, low, close, volume, turnover]
                    # We standardize to: [timestamp, open, high, low, close, volume]
                    kline = [
                        int(item[0]),      # timestamp
                        float(item[1]),    # open
                        float(item[2]),    # high
                        float(item[3]),    # low
                        float(item[4]),    # close
                        float(item[5])     # volume
                    ]
                    klines.append(kline)
                
                # Sort by timestamp (Bybit returns newest first)
                klines.sort(key=lambda x: x[0])
                
                self.logger.info(f"Retrieved {len(klines)} klines for {symbol} from Bybit")
                return klines
            else:
                self.logger.error(f"Failed to get Bybit klines for {symbol}: {response}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting Bybit klines for {symbol}: {str(e)}")
            return None
    
    def get_spot_symbols(self) -> Optional[List[Dict[str, Any]]]:
        """Get spot trading symbols."""
        return self.get_symbols("spot")
    
    def get_futures_symbols(self) -> Optional[List[Dict[str, Any]]]:
        """Get perpetual futures symbols."""
        return self.get_symbols("linear")