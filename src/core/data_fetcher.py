"""
Data fetcher for OHLC cryptocurrency data with multi-threading and progress tracking.
Handles batching, data validation, and period management.
"""

import os
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from PySide6.QtCore import QObject, Signal, QThread, QMutex
import pandas as pd

from api.api_manager import APIManager
from storage.storage_manager import StorageManager, StorageFormat


class DataFetchWorker(QThread):
    """Worker thread for fetching OHLC data."""
    
    # Signals
    progress_updated = Signal(int, int, str)  # current, total, message
    data_fetched = Signal(str, str, int)  # symbol, message, data_count
    error_occurred = Signal(str, str)  # symbol, error_message
    finished_symbol = Signal(str, bool, str)  # symbol, success, message
    
    def __init__(self, api_manager: APIManager, storage_manager: StorageManager, fetch_params: Dict[str, Any]):
        """
        Initialize data fetch worker.
        
        Args:
            api_manager: API manager instance
            storage_manager: Storage manager instance
            fetch_params: Dictionary containing fetch parameters
        """
        super().__init__()
        
        self.api_manager = api_manager
        self.storage_manager = storage_manager
        self.fetch_params = fetch_params
        self.logger = logging.getLogger("data_fetch_worker")
        self.mutex = QMutex()
        self._stop_requested = False
    
    def request_stop(self):
        """Request worker to stop processing."""
        self.mutex.lock()
        try:
            self._stop_requested = True
        finally:
            self.mutex.unlock()
    
    def is_stop_requested(self) -> bool:
        """Check if stop was requested."""
        self.mutex.lock()
        try:
            return self._stop_requested
        finally:
            self.mutex.unlock()
    
    def run(self):
        """Main worker thread execution."""
        try:
            symbols = self.fetch_params['symbols']
            total_symbols = len(symbols)
            
            self.logger.info(f"Starting data fetch for {total_symbols} symbols")
            
            for i, symbol_info in enumerate(symbols):
                if self.is_stop_requested():
                    self.logger.info("Data fetch stopped by user request")
                    break
                
                symbol = symbol_info['symbol']
                exchange = symbol_info.get('exchange', 'Unknown')
                symbol_type = symbol_info.get('category', 'spot')
                
                self.progress_updated.emit(i + 1, total_symbols, f"Fetching {symbol} from {exchange}")
                
                success = self._fetch_symbol_data(symbol, exchange, symbol_type)
                
                if success:
                    self.finished_symbol.emit(symbol, True, f"Successfully fetched data for {symbol}")
                else:
                    self.finished_symbol.emit(symbol, False, f"Failed to fetch data for {symbol}")
                
                # Small delay to prevent overwhelming APIs
                if not self.is_stop_requested():
                    time.sleep(0.5)  # 500ms delay between symbols
            
            self.logger.info("Data fetch worker completed")
            
        except Exception as e:
            self.logger.error(f"Data fetch worker error: {str(e)}")
            self.error_occurred.emit("Worker", f"Unexpected error: {str(e)}")
    
    def _fetch_symbol_data(self, symbol: str, exchange: str, symbol_type: str) -> bool:
        """
        Fetch data for a single symbol.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            interval = self.fetch_params['interval']
            start_time = self.fetch_params.get('start_time')
            end_time = self.fetch_params.get('end_time')
            limit = self.fetch_params.get('limit', 1000)
            
            # Calculate batching if needed
            all_klines = []
            current_start = start_time
            batch_count = 0
            max_batches = 100  # Safety limit
            
            while current_start and current_start < end_time and batch_count < max_batches:
                if self.is_stop_requested():
                    return False
                
                # Calculate batch end time
                batch_end = min(current_start + (limit * self._get_interval_ms(interval)), end_time)
                
                self.data_fetched.emit(symbol, f"Fetching batch {batch_count + 1} for {symbol}", 0)
                
                # Fetch batch
                klines = self.api_manager.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=limit,
                    start_time=current_start,
                    end_time=batch_end,
                    symbol_type=symbol_type,
                    exchange=exchange
                )
                
                if not klines:
                    if batch_count == 0:  # No data at all
                        self.error_occurred.emit(symbol, f"No data available for {symbol}")
                        return False
                    else:  # Some data was fetched
                        break
                
                # Validate and add to collection
                validated_klines = self._validate_klines(klines, symbol)
                if validated_klines:
                    all_klines.extend(validated_klines)
                    self.data_fetched.emit(symbol, f"Fetched {len(validated_klines)} candles", len(validated_klines))
                
                # Prepare for next batch
                if len(klines) < limit:  # Last batch
                    break
                    
                current_start = klines[-1][0] + self._get_interval_ms(interval)  # Next timestamp
                batch_count += 1
                
                # Rate limiting delay between batches
                if not self.is_stop_requested():
                    time.sleep(1)  # 1 second delay between batches
            
            if all_klines:
                # Remove duplicates and sort
                all_klines = self._deduplicate_klines(all_klines)
                
                # Store the data
                storage_success = self._store_data(symbol, exchange, symbol_type, all_klines)
                
                if storage_success:
                    self.data_fetched.emit(symbol, f"Stored {len(all_klines)} candles for {symbol}", len(all_klines))
                    return True
                else:
                    self.error_occurred.emit(symbol, f"Failed to store data for {symbol}")
                    return False
            else:
                self.error_occurred.emit(symbol, f"No valid data received for {symbol}")
                return False
                
        except Exception as e:
            self.error_occurred.emit(symbol, f"Error fetching {symbol}: {str(e)}")
            self.logger.error(f"Error fetching data for {symbol}: {str(e)}")
            return False
    
    def _get_interval_ms(self, interval: str) -> int:
        """Convert interval string to milliseconds."""
        interval_map = {
            '1m': 60 * 1000,
            '5m': 5 * 60 * 1000,
            '15m': 15 * 60 * 1000,
            '30m': 30 * 60 * 1000,
            '1h': 60 * 60 * 1000,
            '4h': 4 * 60 * 60 * 1000,
            '1d': 24 * 60 * 60 * 1000,
            '1w': 7 * 24 * 60 * 60 * 1000
        }
        return interval_map.get(interval, 60 * 1000)  # Default to 1 minute
    
    def _validate_klines(self, klines: List[List], symbol: str) -> List[List]:
        """
        Validate OHLC kline data.
        
        Args:
            klines: Raw kline data
            symbol: Symbol name for logging
            
        Returns:
            Validated kline data
        """
        validated = []
        
        for kline in klines:
            try:
                # Check if kline has required fields
                if len(kline) < 6:
                    continue
                
                timestamp, open_price, high, low, close_price, volume = kline[:6]
                
                # Basic validation
                if not all(isinstance(x, (int, float)) for x in [timestamp, open_price, high, low, close_price, volume]):
                    continue
                
                if high < low or high < max(open_price, close_price) or low > min(open_price, close_price):
                    continue
                
                if timestamp <= 0 or volume < 0:
                    continue
                
                validated.append([int(timestamp), float(open_price), float(high), float(low), float(close_price), float(volume)])
                
            except Exception as e:
                self.logger.warning(f"Invalid kline data for {symbol}: {str(e)}")
                continue
        
        return validated
    
    def _deduplicate_klines(self, klines: List[List]) -> List[List]:
        """Remove duplicate klines and sort by timestamp."""
        # Convert to dict with timestamp as key to remove duplicates
        kline_dict = {}
        for kline in klines:
            timestamp = kline[0]
            kline_dict[timestamp] = kline
        
        # Convert back to list and sort
        unique_klines = list(kline_dict.values())
        unique_klines.sort(key=lambda x: x[0])  # Sort by timestamp
        
        return unique_klines
    
    def _store_data(self, symbol: str, exchange: str, symbol_type: str, klines: List[List]) -> bool:
        """
        Store kline data using the configured storage method.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            symbol_type: Symbol type
            klines: OHLC kline data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            interval = self.fetch_params['interval']
            storage_format = self.fetch_params.get('storage_format', StorageFormat.SQLITE)
            storage_mode = self.fetch_params.get('storage_mode', 'overwrite')
            
            # Store data using storage manager
            results = self.storage_manager.store_data(
                symbol=symbol,
                exchange=exchange,
                interval=interval,
                klines=klines,
                symbol_type=symbol_type,
                format_type=storage_format,
                mode=storage_mode
            )
            
            # Check if storage was successful
            success = any(results.values()) if results else False
            
            if success:
                self.logger.info(f"Successfully stored {len(klines)} klines for {symbol} from {exchange}")
            else:
                self.logger.error(f"Failed to store data for {symbol}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error storing data for {symbol}: {str(e)}")
            return False


class DataFetcher(QObject):
    """Main data fetcher class with multi-threading support."""
    
    # Signals
    fetch_started = Signal(int)  # total_symbols
    fetch_progress = Signal(int, int, str)  # current, total, message
    fetch_completed = Signal(int, int)  # success_count, total_count
    fetch_error = Signal(str, str)  # symbol, error_message
    symbol_completed = Signal(str, bool, str)  # symbol, success, message
    data_received = Signal(str, str, int)  # symbol, message, data_count
    
    def __init__(self, api_manager: APIManager, storage_manager: StorageManager):
        """
        Initialize Data Fetcher.
        
        Args:
            api_manager: API manager instance
            storage_manager: Storage manager instance
        """
        super().__init__()
        
        self.api_manager = api_manager
        self.storage_manager = storage_manager
        self.logger = logging.getLogger("data_fetcher")
        
        # Worker thread
        self.worker = None
        self.worker_thread = None
        
        # Fetch statistics
        self.total_symbols = 0
        self.completed_symbols = 0
        self.successful_symbols = 0
        self.failed_symbols = 0
        
        # Default timeframe periods (in days)
        self.default_periods = {
            '1w': 730,    # 2 years
            '1d': 730,    # 2 years
            '4h': 730,    # 2 years
            '1h': 365,    # 1 year
            '30m': 365,   # 1 year
            '15m': 180,   # 6 months
            '5m': 90,     # 3 months
            '1m': 90      # 3 months
        }
    
    def calculate_time_range(self, interval: str, custom_days: Optional[int] = None) -> Tuple[int, int]:
        """
        Calculate start and end timestamps for data fetching.
        
        Args:
            interval: Time interval
            custom_days: Custom number of days, or None for default
            
        Returns:
            Tuple of (start_timestamp_ms, end_timestamp_ms)
        """
        end_time = datetime.now()
        
        if custom_days:
            days = custom_days
        else:
            days = self.default_periods.get(interval, 365)
        
        start_time = end_time - timedelta(days=days)
        
        start_timestamp = int(start_time.timestamp() * 1000)
        end_timestamp = int(end_time.timestamp() * 1000)
        
        return start_timestamp, end_timestamp
    
    def start_fetch(self, symbols: List[Dict[str, Any]], interval: str, 
                   custom_days: Optional[int] = None, limit: int = 1000,
                   storage_format: StorageFormat = StorageFormat.SQLITE,
                   storage_mode: str = "overwrite"):
        """
        Start fetching OHLC data for multiple symbols.
        
        Args:
            symbols: List of symbol information dictionaries
            interval: Time interval for data
            custom_days: Custom number of days to fetch
            limit: Max candles per API request
            storage_format: Storage format to use
            storage_mode: Storage mode ('overwrite' or 'append')
        """
        if self.is_fetching():
            self.logger.warning("Fetch already in progress")
            return
        
        # Calculate time range
        start_time, end_time = self.calculate_time_range(interval, custom_days)
        
        # Prepare fetch parameters
        fetch_params = {
            'symbols': symbols,
            'interval': interval,
            'start_time': start_time,
            'end_time': end_time,
            'limit': limit,
            'storage_format': storage_format,
            'storage_mode': storage_mode
        }
        
        # Reset statistics
        self.total_symbols = len(symbols)
        self.completed_symbols = 0
        self.successful_symbols = 0
        self.failed_symbols = 0
        
        # Create and start worker thread
        self.worker = DataFetchWorker(self.api_manager, self.storage_manager, fetch_params)
        
        # Connect signals
        self.worker.progress_updated.connect(self._on_progress_updated)
        self.worker.data_fetched.connect(self._on_data_fetched)
        self.worker.error_occurred.connect(self._on_error_occurred)
        self.worker.finished_symbol.connect(self._on_symbol_finished)
        self.worker.finished.connect(self._on_worker_finished)
        
        # Start worker
        self.worker.start()
        
        self.fetch_started.emit(self.total_symbols)
        self.logger.info(f"Started fetching data for {self.total_symbols} symbols")
    
    def stop_fetch(self):
        """Stop the current fetch operation."""
        if self.worker:
            self.worker.request_stop()
            self.logger.info("Requested fetch stop")
    
    def is_fetching(self) -> bool:
        """Check if a fetch operation is currently running."""
        return self.worker is not None and self.worker.isRunning()
    
    def _on_progress_updated(self, current: int, total: int, message: str):
        """Handle progress update from worker."""
        self.fetch_progress.emit(current, total, message)
    
    def _on_data_fetched(self, symbol: str, message: str, data_count: int):
        """Handle data received from worker."""
        self.data_received.emit(symbol, message, data_count)
    
    def _on_error_occurred(self, symbol: str, error_message: str):
        """Handle error from worker."""
        self.fetch_error.emit(symbol, error_message)
    
    def _on_symbol_finished(self, symbol: str, success: bool, message: str):
        """Handle symbol completion from worker."""
        self.completed_symbols += 1
        
        if success:
            self.successful_symbols += 1
        else:
            self.failed_symbols += 1
        
        self.symbol_completed.emit(symbol, success, message)
    
    def _on_worker_finished(self):
        """Handle worker thread completion."""
        self.fetch_completed.emit(self.successful_symbols, self.total_symbols)
        
        self.logger.info(f"Fetch completed: {self.successful_symbols}/{self.total_symbols} successful")
        
        # Clean up worker
        if self.worker:
            self.worker.deleteLater()
            self.worker = None
    
    def get_fetch_statistics(self) -> Dict[str, int]:
        """Get current fetch statistics."""
        return {
            'total_symbols': self.total_symbols,
            'completed_symbols': self.completed_symbols,
            'successful_symbols': self.successful_symbols,
            'failed_symbols': self.failed_symbols,
            'remaining_symbols': self.total_symbols - self.completed_symbols
        }