"""
Storage manager for handling different storage formats.
Provides unified interface for CSV, XLSM, and SQLite storage.
"""

import logging
from typing import List, Dict, Any, Optional
from enum import Enum

from .csv_storage import CSVStorageHandler
from .xlsm_storage import XLSMStorageHandler
from .sqlite_storage import SQLiteStorageHandler


class StorageFormat(Enum):
    """Supported storage formats."""
    CSV = "csv"
    XLSM = "xlsm"
    SQLITE = "sqlite"


class StorageManager:
    """Unified storage manager for OHLC data."""
    
    def __init__(self, data_dir: str = "data", default_format: StorageFormat = StorageFormat.SQLITE):
        """
        Initialize storage manager.
        
        Args:
            data_dir: Base data directory
            default_format: Default storage format
        """
        self.data_dir = data_dir
        self.default_format = default_format
        self.logger = logging.getLogger("storage_manager")
        
        # Initialize storage handlers
        self.handlers = {
            StorageFormat.CSV: CSVStorageHandler(data_dir),
            StorageFormat.XLSM: XLSMStorageHandler(data_dir),
            StorageFormat.SQLITE: SQLiteStorageHandler(data_dir)
        }
        
        self.logger.info(f"Storage manager initialized with default format: {default_format.value}")
    
    def get_handler(self, format_type: StorageFormat):
        """Get storage handler for specified format."""
        return self.handlers.get(format_type)
    
    def store_data(self, symbol: str, exchange: str, interval: str, klines: List[List],
                   symbol_type: str = "spot", format_type: Optional[StorageFormat] = None,
                   mode: str = "overwrite") -> Dict[StorageFormat, bool]:
        """
        Store OHLC data in specified format(s).
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            klines: OHLC kline data
            symbol_type: Symbol type (spot/futures)
            format_type: Storage format, or None to use default
            mode: Storage mode ('overwrite' or 'append')
            
        Returns:
            Dictionary mapping formats to success status
        """
        if format_type is None:
            format_type = self.default_format
        
        results = {}
        
        # Convert single format to list for uniform processing
        formats = [format_type] if isinstance(format_type, StorageFormat) else format_type
        
        for fmt in formats:
            handler = self.get_handler(fmt)
            if handler:
                try:
                    success = handler.store_data(symbol, exchange, interval, klines, symbol_type, mode)
                    results[fmt] = success
                    
                    if success:
                        self.logger.info(f"Successfully stored {symbol} data in {fmt.value} format")
                    else:
                        self.logger.error(f"Failed to store {symbol} data in {fmt.value} format")
                        
                except Exception as e:
                    self.logger.error(f"Error storing {symbol} data in {fmt.value} format: {str(e)}")
                    results[fmt] = False
            else:
                self.logger.error(f"No handler available for format: {fmt}")
                results[fmt] = False
        
        return results
    
    def load_data(self, symbol: str, exchange: str, interval: str, 
                  symbol_type: str = "spot", format_type: Optional[StorageFormat] = None):
        """
        Load OHLC data from specified format.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            format_type: Storage format, or None to try formats in order
            
        Returns:
            Pandas DataFrame with OHLC data or None if not found
        """
        if format_type:
            # Load from specific format
            handler = self.get_handler(format_type)
            if handler:
                return handler.load_data(symbol, exchange, interval, symbol_type)
            return None
        
        # Try formats in priority order
        format_priority = [StorageFormat.SQLITE, StorageFormat.CSV, StorageFormat.XLSM]
        
        for fmt in format_priority:
            handler = self.get_handler(fmt)
            if handler and handler.data_exists(symbol, exchange, interval, symbol_type):
                try:
                    data = handler.load_data(symbol, exchange, interval, symbol_type)
                    if data is not None:
                        self.logger.debug(f"Loaded {symbol} data from {fmt.value} format")
                        return data
                except Exception as e:
                    self.logger.warning(f"Error loading {symbol} from {fmt.value}: {str(e)}")
                    continue
        
        self.logger.warning(f"No data found for {symbol} in any format")
        return None
    
    def data_exists(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot", format_type: Optional[StorageFormat] = None) -> Dict[StorageFormat, bool]:
        """
        Check if data exists in specified format(s).
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            format_type: Storage format, or None to check all formats
            
        Returns:
            Dictionary mapping formats to existence status
        """
        results = {}
        
        if format_type:
            formats = [format_type]
        else:
            formats = list(StorageFormat)
        
        for fmt in formats:
            handler = self.get_handler(fmt)
            if handler:
                try:
                    exists = handler.data_exists(symbol, exchange, interval, symbol_type)
                    results[fmt] = exists
                except Exception as e:
                    self.logger.error(f"Error checking data existence in {fmt.value}: {str(e)}")
                    results[fmt] = False
            else:
                results[fmt] = False
        
        return results
    
    def get_data_info(self, symbol: str, exchange: str, interval: str, 
                      symbol_type: str = "spot") -> Dict[StorageFormat, Optional[Dict[str, Any]]]:
        """
        Get data information from all formats.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            Dictionary mapping formats to data information
        """
        results = {}
        
        for fmt in StorageFormat:
            handler = self.get_handler(fmt)
            if handler:
                try:
                    info = handler.get_data_info(symbol, exchange, interval, symbol_type)
                    results[fmt] = info
                except Exception as e:
                    self.logger.error(f"Error getting data info from {fmt.value}: {str(e)}")
                    results[fmt] = None
            else:
                results[fmt] = None
        
        return results
    
    def delete_data(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot", format_type: Optional[StorageFormat] = None) -> Dict[StorageFormat, bool]:
        """
        Delete data from specified format(s).
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            format_type: Storage format, or None to delete from all formats
            
        Returns:
            Dictionary mapping formats to deletion success status
        """
        results = {}
        
        if format_type:
            formats = [format_type]
        else:
            formats = list(StorageFormat)
        
        for fmt in formats:
            handler = self.get_handler(fmt)
            if handler:
                try:
                    success = handler.delete_data(symbol, exchange, interval, symbol_type)
                    results[fmt] = success
                    
                    if success:
                        self.logger.info(f"Successfully deleted {symbol} data from {fmt.value} format")
                    else:
                        self.logger.warning(f"Failed to delete {symbol} data from {fmt.value} format")
                        
                except Exception as e:
                    self.logger.error(f"Error deleting {symbol} data from {fmt.value}: {str(e)}")
                    results[fmt] = False
            else:
                results[fmt] = False
        
        return results
    
    def get_all_stored_data(self) -> Dict[StorageFormat, List[Dict[str, Any]]]:
        """Get information about all stored data across all formats."""
        results = {}
        
        for fmt in StorageFormat:
            handler = self.get_handler(fmt)
            if handler:
                try:
                    if hasattr(handler, 'get_all_stored_symbols'):
                        # SQLite handler has this method
                        stored_data = handler.get_all_stored_symbols()
                        results[fmt] = stored_data
                    else:
                        # For CSV and XLSM, we'd need to scan directories
                        # This could be implemented later if needed
                        results[fmt] = []
                except Exception as e:
                    self.logger.error(f"Error getting stored data from {fmt.value}: {str(e)}")
                    results[fmt] = []
            else:
                results[fmt] = []
        
        return results
    
    def set_default_format(self, format_type: StorageFormat):
        """Set default storage format."""
        self.default_format = format_type
        self.logger.info(f"Default storage format set to: {format_type.value}")
    
    def get_format_capabilities(self) -> Dict[StorageFormat, Dict[str, Any]]:
        """Get capabilities and characteristics of each storage format."""
        return {
            StorageFormat.CSV: {
                'name': 'CSV Files',
                'description': 'Comma-separated values with optional compression',
                'pros': ['Human readable', 'Universal compatibility', 'Small file size with compression'],
                'cons': ['No built-in querying', 'No data validation'],
                'best_for': 'Data export and sharing',
                'compression': True,
                'indexing': False,
                'querying': False
            },
            StorageFormat.XLSM: {
                'name': 'Excel Workbooks',
                'description': 'Excel files with multiple worksheets',
                'pros': ['Rich formatting', 'Multiple intervals per file', 'Built-in analysis tools'],
                'cons': ['Larger file sizes', 'Excel dependency for full features'],
                'best_for': 'Analysis and reporting',
                'compression': False,
                'indexing': False,
                'querying': False
            },
            StorageFormat.SQLITE: {
                'name': 'SQLite Database',
                'description': 'Lightweight SQL database with indexing',
                'pros': ['Fast querying', 'Data integrity', 'Compact storage', 'ACID compliance'],
                'cons': ['Binary format', 'SQL knowledge helpful'],
                'best_for': 'Application storage and fast queries',
                'compression': True,
                'indexing': True,
                'querying': True
            }
        }