"""
Binance API client for public endpoints.
Provides access to Binance's public API for symbols and OHLC data.
"""

from typing import Dict, Any, Optional, List
from .base_client import BaseAPIClient
import logging


class BinanceClient(BaseAPIClient):
    """Binance exchange API client."""
    
    def __init__(self):
        """Initialize Binance API client."""
        super().__init__(
            name="Binance",
            base_url="https://api.binance.com",
            rate_limit=20  # 20 requests per second for public endpoints
        )
        
        # Binance specific mappings
        self.interval_mapping = {
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '4h': '4h',
            '1d': '1d',
            '1w': '1w'
        }
    
    def test_connection(self) -> bool:
        """Test connection to Binance API."""
        try:
            response = self._make_request("/api/v3/ping", retries=1)
            if response == {}:  # Binance ping returns empty dict
                self.logger.info("Binance connection test successful")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Binance connection test failed: {str(e)}")
            return False
    
    def get_symbols(self, symbol_type: str = "spot") -> Optional[List[Dict[str, Any]]]:
        """
        Get trading symbols from Binance.
        
        Args:
            symbol_type: 'spot' for spot trading, 'futures' for perpetual futures
            
        Returns:
            List of symbol information or None if failed
        """
        try:
            if symbol_type == "spot":
                endpoint = "/api/v3/exchangeInfo"
                base_url = "https://api.binance.com"
            elif symbol_type == "futures":
                endpoint = "/fapi/v1/exchangeInfo"
                base_url = "https://fapi.binance.com"
            else:
                self.logger.error(f"Unsupported symbol type: {symbol_type}")
                return None
            
            # Temporarily change base URL for futures
            original_base_url = self.base_url
            self.base_url = base_url
            
            response = self._make_request(endpoint)
            
            # Restore original base URL
            self.base_url = original_base_url
            
            if response and 'symbols' in response:
                symbols = []
                for item in response['symbols']:
                    # Only include active symbols
                    if item.get('status') == 'TRADING':
                        symbol_info = {
                            'symbol': item.get('symbol'),
                            'baseAsset': item.get('baseAsset'),
                            'quoteAsset': item.get('quoteAsset'),
                            'status': item.get('status'),
                            'category': symbol_type,
                            'exchange': self.name
                        }
                        symbols.append(symbol_info)
                
                self.logger.info(f"Retrieved {len(symbols)} {symbol_type} symbols from Binance")
                return symbols
            else:
                self.logger.error(f"Failed to get Binance symbols: {response}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting Binance symbols: {str(e)}")
            return None
    
    def get_klines(self, symbol: str, interval: str, limit: int = 1000, 
                   start_time: Optional[int] = None, end_time: Optional[int] = None,
                   symbol_type: str = "spot") -> Optional[List[List]]:
        """
        Get OHLC kline data from Binance.
        
        Args:
            symbol: Trading symbol (e.g., 'BTCUSDT')
            interval: Time interval ('1m', '5m', '15m', '30m', '1h', '4h', '1d', '1w')
            limit: Number of data points (max 1000)
            start_time: Start timestamp in milliseconds
            end_time: End timestamp in milliseconds
            symbol_type: 'spot' or 'futures'
            
        Returns:
            List of OHLC data or None if failed
            Format: [timestamp, open, high, low, close, volume]
        """
        try:
            # Convert interval to Binance format
            binance_interval = self.interval_mapping.get(interval)
            if not binance_interval:
                self.logger.error(f"Unsupported interval: {interval}")
                return None
            
            if symbol_type == "spot":
                endpoint = "/api/v3/klines"
                base_url = "https://api.binance.com"
            elif symbol_type == "futures":
                endpoint = "/fapi/v1/klines"
                base_url = "https://fapi.binance.com"
            else:
                self.logger.error(f"Unsupported symbol type: {symbol_type}")
                return None
            
            params = {
                'symbol': symbol,
                'interval': binance_interval,
                'limit': min(limit, 1000)  # Binance max is 1000
            }
            
            if start_time:
                params['startTime'] = start_time
            if end_time:
                params['endTime'] = end_time
            
            # Temporarily change base URL for futures
            original_base_url = self.base_url
            self.base_url = base_url
            
            response = self._make_request(endpoint, params)
            
            # Restore original base URL
            self.base_url = original_base_url
            
            if response and isinstance(response, list):
                klines = []
                for item in response:
                    # Binance returns: [timestamp, open, high, low, close, volume, ...]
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
                
                self.logger.info(f"Retrieved {len(klines)} klines for {symbol} from Binance")
                return klines
            else:
                self.logger.error(f"Failed to get Binance klines for {symbol}: {response}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting Binance klines for {symbol}: {str(e)}")
            return None
    
    def get_spot_symbols(self) -> Optional[List[Dict[str, Any]]]:
        """Get spot trading symbols."""
        return self.get_symbols("spot")
    
    def get_futures_symbols(self) -> Optional[List[Dict[str, Any]]]:
        """Get perpetual futures symbols."""
        return self.get_symbols("futures")