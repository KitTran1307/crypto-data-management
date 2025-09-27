"""
Symbol manager for fetching, caching, and managing cryptocurrency trading symbols.
Handles automatic refresh, validation, and cross-platform file operations.
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from PySide6.QtCore import QObject, Signal, QTimer

from api.api_manager import APIManager


class SymbolManager(QObject):
    """Manages cryptocurrency trading symbols with caching and validation."""
    
    # Signals for GUI updates
    symbols_updated = Signal(str, str, int)  # exchange, symbol_type, count
    symbols_loading = Signal(str, str)  # exchange, symbol_type
    symbols_error = Signal(str, str, str)  # exchange, symbol_type, error_message
    cache_status_changed = Signal(str, str, bool, str)  # exchange, symbol_type, is_cached, cache_age
    
    def __init__(self, api_manager: APIManager, data_dir: str = "data"):
        """
        Initialize Symbol Manager.
        
        Args:
            api_manager: API manager instance
            data_dir: Base data directory path
        """
        super().__init__()
        
        self.api_manager = api_manager
        self.data_dir = data_dir
        self.symbols_dir = os.path.join(data_dir, "symbols")
        
        # Create directories if they don't exist
        os.makedirs(self.symbols_dir, exist_ok=True)
        for exchange in ['bybit', 'binance', 'kraken']:
            os.makedirs(os.path.join(self.symbols_dir, exchange), exist_ok=True)
        
        self.logger = logging.getLogger("symbol_manager")
        
        # Cache settings
        self.cache_expiry_hours = 24
        self.auto_refresh_enabled = True
        
        # Auto-refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self._auto_refresh_symbols)
        
        # In-memory cache
        self.symbol_cache = {}
        
        # Load existing cached symbols
        self._load_cached_symbols()
    
    def _get_cache_file_path(self, exchange: str, symbol_type: str) -> str:
        """Get the cache file path for symbols."""
        exchange_lower = exchange.lower()
        filename = f"{symbol_type}.json"
        return os.path.join(self.symbols_dir, exchange_lower, filename)
    
    def _is_cache_valid(self, file_path: str) -> bool:
        """Check if cache file is valid and not expired."""
        try:
            if not os.path.exists(file_path):
                return False
            
            # Check file age
            file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            expiry_time = datetime.now() - timedelta(hours=self.cache_expiry_hours)
            
            is_valid = file_mtime > expiry_time
            self.logger.debug(f"Cache file {file_path} is {'valid' if is_valid else 'expired'}")
            return is_valid
            
        except Exception as e:
            self.logger.error(f"Error checking cache validity: {str(e)}")
            return False
    
    def _get_cache_age(self, file_path: str) -> str:
        """Get human-readable cache age."""
        try:
            if not os.path.exists(file_path):
                return "No cache"
            
            file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            age = datetime.now() - file_mtime
            
            if age.days > 0:
                return f"{age.days} days ago"
            elif age.seconds > 3600:
                hours = age.seconds // 3600
                return f"{hours} hours ago"
            elif age.seconds > 60:
                minutes = age.seconds // 60
                return f"{minutes} minutes ago"
            else:
                return "Just now"
                
        except Exception as e:
            self.logger.error(f"Error getting cache age: {str(e)}")
            return "Unknown"
    
    def _save_symbols_to_cache(self, exchange: str, symbol_type: str, symbols: List[Dict[str, Any]]) -> bool:
        """Save symbols to cache file."""
        try:
            file_path = self._get_cache_file_path(exchange, symbol_type)
            
            # Prepare cache data
            cache_data = {
                'exchange': exchange,
                'symbol_type': symbol_type,
                'timestamp': datetime.now().isoformat(),
                'count': len(symbols),
                'symbols': symbols
            }
            
            # Save to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)
            
            # Update in-memory cache
            cache_key = f"{exchange}_{symbol_type}"
            self.symbol_cache[cache_key] = {
                'data': symbols,
                'timestamp': datetime.now(),
                'file_path': file_path
            }
            
            self.logger.info(f"Saved {len(symbols)} {symbol_type} symbols for {exchange} to cache")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving symbols to cache: {str(e)}")
            return False
    
    def _load_symbols_from_cache(self, exchange: str, symbol_type: str) -> Optional[List[Dict[str, Any]]]:
        """Load symbols from cache file."""
        try:
            file_path = self._get_cache_file_path(exchange, symbol_type)
            
            if not os.path.exists(file_path):
                return None
            
            with open(file_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            symbols = cache_data.get('symbols', [])
            
            # Validate cache data
            if not self._validate_symbols(symbols):
                self.logger.warning(f"Invalid cached symbols for {exchange} {symbol_type}")
                return None
            
            # Update in-memory cache
            cache_key = f"{exchange}_{symbol_type}"
            self.symbol_cache[cache_key] = {
                'data': symbols,
                'timestamp': datetime.fromisoformat(cache_data.get('timestamp', datetime.now().isoformat())),
                'file_path': file_path
            }
            
            self.logger.info(f"Loaded {len(symbols)} {symbol_type} symbols for {exchange} from cache")
            return symbols
            
        except Exception as e:
            self.logger.error(f"Error loading symbols from cache: {str(e)}")
            return None
    
    def _validate_symbols(self, symbols: List[Dict[str, Any]]) -> bool:
        """Validate symbol list for basic integrity."""
        try:
            if not symbols or not isinstance(symbols, list):
                return False
            
            # Check if all symbols have required fields
            required_fields = ['symbol', 'exchange']
            for symbol in symbols[:10]:  # Check first 10 symbols
                if not isinstance(symbol, dict):
                    return False
                for field in required_fields:
                    if field not in symbol:
                        return False
            
            return True
            
        except Exception:
            return False
    
    def _load_cached_symbols(self):
        """Load all cached symbols into memory."""
        exchanges = ['Bybit', 'Binance', 'Kraken']
        symbol_types = ['spot', 'futures']
        
        for exchange in exchanges:
            for symbol_type in symbol_types:
                cache_key = f"{exchange}_{symbol_type}"
                file_path = self._get_cache_file_path(exchange, symbol_type)
                
                if os.path.exists(file_path):
                    symbols = self._load_symbols_from_cache(exchange, symbol_type)
                    if symbols:
                        is_valid = self._is_cache_valid(file_path)
                        cache_age = self._get_cache_age(file_path)
                        self.cache_status_changed.emit(exchange, symbol_type, True, cache_age)
                    else:
                        self.cache_status_changed.emit(exchange, symbol_type, False, "Invalid cache")
                else:
                    self.cache_status_changed.emit(exchange, symbol_type, False, "No cache")
    
    def get_symbols(self, exchange: str, symbol_type: str, force_refresh: bool = False) -> Optional[List[Dict[str, Any]]]:
        """
        Get symbols for specified exchange and type.
        
        Args:
            exchange: Exchange name ('Bybit', 'Binance', 'Kraken')
            symbol_type: Symbol type ('spot', 'futures')
            force_refresh: Force refresh from API even if cache is valid
            
        Returns:
            List of symbol information or None if failed
        """
        cache_key = f"{exchange}_{symbol_type}"
        file_path = self._get_cache_file_path(exchange, symbol_type)
        
        # Check cache first (unless force refresh)
        if not force_refresh and self._is_cache_valid(file_path):
            cached_symbols = self._load_symbols_from_cache(exchange, symbol_type)
            if cached_symbols:
                cache_age = self._get_cache_age(file_path)
                self.cache_status_changed.emit(exchange, symbol_type, True, cache_age)
                return cached_symbols
        
        # Fetch from API
        self.symbols_loading.emit(exchange, symbol_type)
        
        try:
            if symbol_type == 'spot':
                symbols = self.api_manager.get_symbols('spot', exchange)
            elif symbol_type == 'futures':
                symbols = self.api_manager.get_symbols('futures', exchange)
            else:
                self.symbols_error.emit(exchange, symbol_type, f"Unsupported symbol type: {symbol_type}")
                return None
            
            if symbols:
                # Validate symbols
                if not self._validate_symbols(symbols):
                    self.symbols_error.emit(exchange, symbol_type, "Invalid symbol data received from API")
                    return None
                
                # Save to cache
                if self._save_symbols_to_cache(exchange, symbol_type, symbols):
                    cache_age = self._get_cache_age(file_path)
                    self.cache_status_changed.emit(exchange, symbol_type, True, cache_age)
                
                self.symbols_updated.emit(exchange, symbol_type, len(symbols))
                self.logger.info(f"Successfully fetched {len(symbols)} {symbol_type} symbols for {exchange}")
                return symbols
            else:
                error_msg = f"No symbols received from {exchange} API"
                self.symbols_error.emit(exchange, symbol_type, error_msg)
                
                # Try to return cached data even if expired
                cached_symbols = self._load_symbols_from_cache(exchange, symbol_type)
                if cached_symbols:
                    self.logger.warning(f"Using expired cache for {exchange} {symbol_type}")
                    cache_age = self._get_cache_age(file_path) + " (expired)"
                    self.cache_status_changed.emit(exchange, symbol_type, True, cache_age)
                    return cached_symbols
                
                return None
                
        except Exception as e:
            error_msg = f"Error fetching symbols: {str(e)}"
            self.symbols_error.emit(exchange, symbol_type, error_msg)
            self.logger.error(f"Error fetching {symbol_type} symbols for {exchange}: {str(e)}")
            
            # Try to return cached data
            cached_symbols = self._load_symbols_from_cache(exchange, symbol_type)
            if cached_symbols:
                cache_age = self._get_cache_age(file_path) + " (fallback)"
                self.cache_status_changed.emit(exchange, symbol_type, True, cache_age)
                return cached_symbols
            
            return None
    
    def refresh_all_symbols(self, force_refresh: bool = False):
        """Refresh symbols for all exchanges and types."""
        exchanges = ['Bybit', 'Binance', 'Kraken']
        symbol_types = ['spot', 'futures']
        
        self.logger.info("Starting refresh of all symbols")
        
        for exchange in exchanges:
            for symbol_type in symbol_types:
                try:
                    self.get_symbols(exchange, symbol_type, force_refresh)
                except Exception as e:
                    self.logger.error(f"Error refreshing {exchange} {symbol_type}: {str(e)}")
    
    def _auto_refresh_symbols(self):
        """Auto-refresh symbols (called by timer)."""
        if self.auto_refresh_enabled:
            self.logger.info("Auto-refreshing symbols")
            self.refresh_all_symbols(force_refresh=False)
    
    def start_auto_refresh(self, interval_hours: int = 24):
        """Start automatic symbol refresh timer."""
        self.auto_refresh_enabled = True
        interval_ms = interval_hours * 60 * 60 * 1000  # Convert to milliseconds
        self.refresh_timer.start(interval_ms)
        self.logger.info(f"Started auto-refresh with {interval_hours}h interval")
    
    def stop_auto_refresh(self):
        """Stop automatic symbol refresh timer."""
        self.auto_refresh_enabled = False
        self.refresh_timer.stop()
        self.logger.info("Stopped auto-refresh")
    
    def get_cached_symbols(self, exchange: str, symbol_type: str) -> Optional[List[Dict[str, Any]]]:
        """Get symbols from memory cache without API call."""
        cache_key = f"{exchange}_{symbol_type}"
        
        if cache_key in self.symbol_cache:
            return self.symbol_cache[cache_key]['data']
        
        # Try to load from file cache
        return self._load_symbols_from_cache(exchange, symbol_type)
    
    def get_all_cached_symbols(self) -> Dict[str, Dict[str, List[Dict[str, Any]]]]:
        """Get all cached symbols organized by exchange and type."""
        all_symbols = {}
        exchanges = ['Bybit', 'Binance', 'Kraken']
        symbol_types = ['spot', 'futures']
        
        for exchange in exchanges:
            all_symbols[exchange] = {}
            for symbol_type in symbol_types:
                symbols = self.get_cached_symbols(exchange, symbol_type)
                all_symbols[exchange][symbol_type] = symbols or []
        
        return all_symbols
    
    def search_symbols(self, query: str, exchange: str = None, symbol_type: str = None) -> List[Dict[str, Any]]:
        """
        Search symbols by query string.
        
        Args:
            query: Search query (symbol name)
            exchange: Filter by exchange (optional)
            symbol_type: Filter by symbol type (optional)
            
        Returns:
            List of matching symbols
        """
        results = []
        query_lower = query.lower()
        
        all_symbols = self.get_all_cached_symbols()
        
        for ex_name, symbol_types_dict in all_symbols.items():
            if exchange and ex_name != exchange:
                continue
                
            for st_name, symbols in symbol_types_dict.items():
                if symbol_type and st_name != symbol_type:
                    continue
                
                for symbol in symbols:
                    symbol_name = symbol.get('symbol', '').lower()
                    if query_lower in symbol_name:
                        results.append(symbol)
        
        return results
    
    def get_cache_status(self) -> Dict[str, Dict[str, Dict[str, Any]]]:
        """Get cache status for all exchanges and symbol types."""
        status = {}
        exchanges = ['Bybit', 'Binance', 'Kraken']
        symbol_types = ['spot', 'futures']
        
        for exchange in exchanges:
            status[exchange] = {}
            for symbol_type in symbol_types:
                file_path = self._get_cache_file_path(exchange, symbol_type)
                cache_key = f"{exchange}_{symbol_type}"
                
                is_cached = cache_key in self.symbol_cache or os.path.exists(file_path)
                is_valid = self._is_cache_valid(file_path)
                cache_age = self._get_cache_age(file_path)
                count = len(self.symbol_cache[cache_key]['data']) if cache_key in self.symbol_cache else 0
                
                status[exchange][symbol_type] = {
                    'is_cached': is_cached,
                    'is_valid': is_valid,
                    'cache_age': cache_age,
                    'count': count,
                    'file_path': file_path
                }
        
        return status