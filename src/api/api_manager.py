"""
API Manager for coordinating multiple exchange API clients.
Handles connection priorities, failover, and status monitoring.
"""

import logging
import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from PySide6.QtCore import QObject, Signal

from .bybit_client import BybitClient
from .binance_client import BinanceClient
from .base_client import ConnectionStatus


class APIManager(QObject):
    """Manages multiple exchange API clients with priority and failover."""
    
    # Signals for GUI updates
    status_updated = Signal(str, dict)  # exchange_name, status_info
    connection_failed = Signal(str, str)  # exchange_name, error_message
    all_connections_failed = Signal(list)  # list of error messages
    
    def __init__(self, config_path: str = "config.json"):
        """
        Initialize API Manager.
        
        Args:
            config_path: Path to configuration file
        """
        super().__init__()
        
        self.config_path = config_path
        self.logger = logging.getLogger("api_manager")
        
        # Initialize clients
        self.clients = {
            'Bybit': BybitClient(),
            'Binance': BinanceClient()
        }
        
        # Default priority order
        self.default_priority = ['Bybit', 'Binance']
        self.priority_order = self.default_priority.copy()
        
        # Load configuration
        self.config = self._load_config()
        self._apply_config()
        
        # Status tracking
        self.last_successful_client = None
        self.connection_attempts = {}
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    self.logger.info(f"Loaded configuration from {self.config_path}")
                    return config
        except Exception as e:
            self.logger.error(f"Error loading config: {str(e)}")
        
        # Return default config
        return {
            'api_priority': self.default_priority,
            'symbol_excludes': [],
            'auto_refresh_symbols': True,
            'refresh_interval_hours': 24
        }
    
    def _apply_config(self):
        """Apply configuration settings."""
        try:
            # Set priority order
            config_priority = self.config.get('api_priority', self.default_priority)
            # Validate priority list
            valid_priority = [name for name in config_priority if name in self.clients]
            # Add any missing clients
            for name in self.clients:
                if name not in valid_priority:
                    valid_priority.append(name)
            
            self.priority_order = valid_priority
            self.logger.info(f"Applied priority order: {self.priority_order}")
            
        except Exception as e:
            self.logger.error(f"Error applying config: {str(e)}")
    
    def save_config(self):
        """Save current configuration to file."""
        try:
            self.config['api_priority'] = self.priority_order
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            
            self.logger.info(f"Saved configuration to {self.config_path}")
            
        except Exception as e:
            self.logger.error(f"Error saving config: {str(e)}")
    
    def set_priority_order(self, priority_order: List[str]):
        """
        Set the priority order for API clients.
        
        Args:
            priority_order: List of exchange names in priority order
        """
        # Validate priority order
        valid_order = [name for name in priority_order if name in self.clients]
        
        # Add missing clients at the end
        for name in self.clients:
            if name not in valid_order:
                valid_order.append(name)
        
        self.priority_order = valid_order
        self.config['api_priority'] = valid_order
        self.save_config()
        
        self.logger.info(f"Updated priority order: {self.priority_order}")
    
    def test_all_connections(self) -> Dict[str, bool]:
        """
        Test connections to all exchanges.
        
        Returns:
            Dictionary mapping exchange names to connection success status
        """
        results = {}
        
        for name in self.priority_order:
            client = self.clients[name]
            try:
                success = client.test_connection()
                results[name] = success
                
                # Emit status update signal
                status_info = client.get_status_info()
                self.status_updated.emit(name, status_info)
                
                if not success:
                    self.connection_failed.emit(name, client.last_error or "Connection test failed")
                
                self.logger.info(f"{name} connection test: {'SUCCESS' if success else 'FAILED'}")
                
            except Exception as e:
                results[name] = False
                error_msg = f"Connection test error: {str(e)}"
                self.connection_failed.emit(name, error_msg)
                self.logger.error(f"{name} connection test failed: {str(e)}")
        
        # Check if all connections failed
        if not any(results.values()):
            error_messages = []
            for name, client in self.clients.items():
                if client.last_error:
                    error_messages.append(f"{name}: {client.last_error}")
                else:
                    error_messages.append(f"{name}: Connection failed")
            
            self.all_connections_failed.emit(error_messages)
        
        return results
    
    def get_working_client(self, retry_failed: bool = True) -> Optional[Any]:
        """
        Get the first working API client based on priority order.
        
        Args:
            retry_failed: Whether to retry previously failed connections
            
        Returns:
            Working API client or None if all failed
        """
        for name in self.priority_order:
            client = self.clients[name]
            
            # Skip if recently failed (unless retry_failed is True)
            if not retry_failed and name in self.connection_attempts:
                last_attempt = self.connection_attempts[name]
                if datetime.now() - last_attempt < timedelta(minutes=5):
                    continue
            
            # Test connection
            if client.test_connection():
                self.last_successful_client = client
                self.logger.info(f"Using {name} as working client")
                return client
            else:
                self.connection_attempts[name] = datetime.now()
        
        self.logger.error("No working API clients available")
        return None
    
    def get_symbols(self, symbol_type: str = "spot", exchange: str = None) -> Optional[List[Dict[str, Any]]]:
        """
        Get trading symbols from exchanges.
        
        Args:
            symbol_type: 'spot' or 'futures'
            exchange: Specific exchange name, or None for auto-selection
            
        Returns:
            List of symbol information or None if failed
        """
        if exchange:
            # Use specific exchange
            if exchange in self.clients:
                client = self.clients[exchange]
                if symbol_type == "spot":
                    return client.get_spot_symbols()
                elif symbol_type == "futures":
                    return client.get_futures_symbols()
            return None
        
        # Try exchanges in priority order
        for name in self.priority_order:
            client = self.clients[name]
            try:
                if symbol_type == "spot":
                    symbols = client.get_spot_symbols()
                elif symbol_type == "futures":
                    symbols = client.get_futures_symbols()
                else:
                    continue
                
                if symbols:
                    self.logger.info(f"Retrieved {len(symbols)} {symbol_type} symbols from {name}")
                    return symbols
                    
            except Exception as e:
                self.logger.error(f"Error getting symbols from {name}: {str(e)}")
                continue
        
        self.logger.error(f"Failed to get {symbol_type} symbols from all exchanges")
        return None
    
    def get_klines(self, symbol: str, interval: str, limit: int = 1000,
                   start_time: Optional[int] = None, end_time: Optional[int] = None,
                   symbol_type: str = "spot", exchange: str = None) -> Optional[List[List]]:
        """
        Get OHLC kline data from exchanges.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Number of data points
            start_time: Start timestamp
            end_time: End timestamp
            symbol_type: 'spot' or 'futures'
            exchange: Specific exchange name, or None for auto-selection
            
        Returns:
            List of OHLC data or None if failed
        """
        if exchange:
            # Use specific exchange
            if exchange in self.clients:
                client = self.clients[exchange]
                return client.get_klines(symbol, interval, limit, start_time, end_time, symbol_type)
            return None
        
        # Try exchanges in priority order
        for name in self.priority_order:
            client = self.clients[name]
            try:
                klines = client.get_klines(symbol, interval, limit, start_time, end_time, symbol_type)
                if klines:
                    self.logger.info(f"Retrieved {len(klines)} klines for {symbol} from {name}")
                    return klines
                    
            except Exception as e:
                self.logger.error(f"Error getting klines from {name}: {str(e)}")
                continue
        
        self.logger.error(f"Failed to get klines for {symbol} from all exchanges")
        return None
    
    def get_all_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status information for all API clients."""
        status = {}
        for name, client in self.clients.items():
            status[name] = client.get_status_info()
        return status
    
    def get_client_by_name(self, name: str) -> Optional[Any]:
        """Get specific API client by name."""
        return self.clients.get(name)