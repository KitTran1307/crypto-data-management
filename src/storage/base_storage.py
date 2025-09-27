"""
Base storage handler for OHLC data.
Provides common interface and functionality for all storage formats.
"""

import os
import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd


class BaseStorageHandler(ABC):
    """Abstract base class for storage handlers."""
    
    def __init__(self, data_dir: str = "data"):
        """
        Initialize base storage handler.
        
        Args:
            data_dir: Base data directory
        """
        self.data_dir = data_dir
        self.ohlc_dir = os.path.join(data_dir, "ohlc")
        self.logger = logging.getLogger(f"storage.{self.__class__.__name__.lower()}")
        
        # Create base directories
        os.makedirs(self.ohlc_dir, exist_ok=True)
    
    def _create_dataframe(self, klines: List[List]) -> pd.DataFrame:
        """
        Convert kline data to pandas DataFrame.
        
        Args:
            klines: List of OHLC kline data
            
        Returns:
            Pandas DataFrame with OHLC data
        """
        if not klines:
            return pd.DataFrame()
        
        # Create DataFrame
        df = pd.DataFrame(klines, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        
        # Convert timestamp to datetime
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # Set timestamp as index
        df.set_index('timestamp', inplace=True)
        
        # Ensure proper data types
        df['open'] = df['open'].astype(float)
        df['high'] = df['high'].astype(float)
        df['low'] = df['low'].astype(float)
        df['close'] = df['close'].astype(float)
        df['volume'] = df['volume'].astype(float)
        
        return df
    
    def _get_file_path(self, symbol: str, exchange: str, interval: str, symbol_type: str = "spot") -> str:
        """
        Get file path for storing data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            File path for data storage
        """
        # Create directory structure: data/ohlc/{exchange}/{symbol_type}/{interval}/
        dir_path = os.path.join(self.ohlc_dir, exchange.lower(), symbol_type, interval)
        os.makedirs(dir_path, exist_ok=True)
        
        # Generate filename
        filename = f"{symbol}_{interval}.{self.get_file_extension()}"
        return os.path.join(dir_path, filename)
    
    @abstractmethod
    def get_file_extension(self) -> str:
        """Get file extension for this storage format."""
        pass
    
    @abstractmethod
    def store_data(self, symbol: str, exchange: str, interval: str, klines: List[List],
                   symbol_type: str = "spot", mode: str = "overwrite") -> bool:
        """
        Store OHLC data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            klines: OHLC kline data
            symbol_type: Symbol type (spot/futures)
            mode: Storage mode ('overwrite' or 'append')
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    def load_data(self, symbol: str, exchange: str, interval: str, 
                  symbol_type: str = "spot") -> Optional[pd.DataFrame]:
        """
        Load OHLC data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            Pandas DataFrame with OHLC data or None if not found
        """
        pass
    
    @abstractmethod
    def data_exists(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Check if data exists for given parameters.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            True if data exists, False otherwise
        """
        pass
    
    def get_data_info(self, symbol: str, exchange: str, interval: str, 
                      symbol_type: str = "spot") -> Optional[Dict[str, Any]]:
        """
        Get information about stored data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            Dictionary with data information or None if not found
        """
        try:
            file_path = self._get_file_path(symbol, exchange, interval, symbol_type)
            
            if not os.path.exists(file_path):
                return None
            
            # Get file stats
            stat = os.stat(file_path)
            file_size = stat.st_size
            modified_time = datetime.fromtimestamp(stat.st_mtime)
            
            # Try to get data count
            try:
                df = self.load_data(symbol, exchange, interval, symbol_type)
                data_count = len(df) if df is not None else 0
                
                if data_count > 0:
                    start_time = df.index.min()
                    end_time = df.index.max()
                    start_date = pd.to_datetime(start_time, unit='ms')
                    end_date = pd.to_datetime(end_time, unit='ms')
                else:
                    start_date = None
                    end_date = None
                    
            except Exception:
                data_count = 0
                start_date = None
                end_date = None
            
            return {
                'symbol': symbol,
                'exchange': exchange,
                'interval': interval,
                'symbol_type': symbol_type,
                'file_path': file_path,
                'file_size': file_size,
                'file_size_mb': round(file_size / (1024 * 1024), 2),
                'modified_time': modified_time,
                'data_count': data_count,
                'start_date': start_date,
                'end_date': end_date
            }
            
        except Exception as e:
            self.logger.error(f"Error getting data info for {symbol}: {str(e)}")
            return None
    
    def delete_data(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Delete stored data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            file_path = self._get_file_path(symbol, exchange, interval, symbol_type)
            
            if os.path.exists(file_path):
                os.remove(file_path)
                self.logger.info(f"Deleted data file: {file_path}")
                return True
            else:
                self.logger.warning(f"Data file not found: {file_path}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error deleting data for {symbol}: {str(e)}")
            return False