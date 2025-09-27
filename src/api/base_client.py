"""
Base API client class for cryptocurrency exchanges.
Provides common functionality for rate limiting, error handling, and connection monitoring.
"""

import time
import logging
import requests
from typing import Dict, Any, Optional, List
from enum import Enum
from datetime import datetime, timedelta
import json


class ConnectionStatus(Enum):
    """Status of API connection."""
    CONNECTED = "Connected"
    FAILED = "Failed"
    TIMEOUT = "Timeout"
    RATE_LIMITED = "Rate Limited"
    DISCONNECTED = "Disconnected"


class BaseAPIClient:
    """Base class for all exchange API clients."""
    
    def __init__(self, name: str, base_url: str, rate_limit: int = 10):
        """
        Initialize base API client.
        
        Args:
            name: Exchange name
            base_url: Base URL for API
            rate_limit: Requests per second limit
        """
        self.name = name
        self.base_url = base_url.rstrip('/')
        self.rate_limit = rate_limit
        self.session = requests.Session()
        
        # Connection status tracking
        self.status = ConnectionStatus.DISCONNECTED
        self.last_request_time = 0
        self.last_error = None
        self.last_error_time = None
        self.request_count = 0
        self.success_count = 0
        
        # Rate limiting
        self.request_times = []
        
        # Setup logging
        self.logger = logging.getLogger(f"api.{name.lower()}")
        
        # Setup session headers
        self.session.headers.update({
            'User-Agent': 'CryptoDataManager/1.0.0',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
    
    def _wait_for_rate_limit(self):
        """Implement rate limiting using token bucket algorithm."""
        current_time = time.time()
        
        # Remove old request times (older than 1 second)
        self.request_times = [t for t in self.request_times if current_time - t < 1.0]
        
        # If we're at the rate limit, wait
        if len(self.request_times) >= self.rate_limit:
            sleep_time = 1.0 - (current_time - self.request_times[0])
            if sleep_time > 0:
                self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
                time.sleep(sleep_time)
        
        # Add current request time
        self.request_times.append(current_time)
        self.last_request_time = current_time
    
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None, retries: int = 3) -> Optional[Dict[str, Any]]:
        """
        Make HTTP request with rate limiting and error handling.
        
        Args:
            endpoint: API endpoint
            params: Request parameters
            retries: Number of retry attempts
            
        Returns:
            API response as dictionary or None if failed
        """
        if params is None:
            params = {}
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        for attempt in range(retries + 1):
            try:
                # Rate limiting
                self._wait_for_rate_limit()
                
                # Make request
                self.logger.debug(f"Making request to {url} with params: {params}")
                response = self.session.get(url, params=params, timeout=30)
                self.request_count += 1
                
                # Handle rate limiting response
                if response.status_code == 429:
                    self.status = ConnectionStatus.RATE_LIMITED
                    retry_after = int(response.headers.get('Retry-After', 60))
                    self.last_error = f"Rate limited. Retry after {retry_after}s"
                    self.last_error_time = datetime.now()
                    
                    if attempt < retries:
                        self.logger.warning(f"Rate limited, waiting {retry_after}s before retry {attempt + 1}/{retries}")
                        time.sleep(retry_after)
                        continue
                    else:
                        return None
                
                # Handle other HTTP errors
                if not response.ok:
                    self.status = ConnectionStatus.FAILED
                    self.last_error = f"HTTP {response.status_code}: {response.text[:100]}"
                    self.last_error_time = datetime.now()
                    
                    if attempt < retries:
                        wait_time = 2 ** attempt  # Exponential backoff
                        self.logger.warning(f"Request failed, retrying in {wait_time}s (attempt {attempt + 1}/{retries})")
                        time.sleep(wait_time)
                        continue
                    else:
                        return None
                
                # Parse JSON response
                try:
                    data = response.json()
                    self.status = ConnectionStatus.CONNECTED
                    self.success_count += 1
                    self.last_error = None
                    return data
                    
                except json.JSONDecodeError as e:
                    self.status = ConnectionStatus.FAILED
                    self.last_error = f"Invalid JSON response: {str(e)}"
                    self.last_error_time = datetime.now()
                    
                    if attempt < retries:
                        wait_time = 2 ** attempt
                        time.sleep(wait_time)
                        continue
                    else:
                        return None
                        
            except requests.exceptions.Timeout:
                self.status = ConnectionStatus.TIMEOUT
                self.last_error = "Request timeout"
                self.last_error_time = datetime.now()
                
                if attempt < retries:
                    self.logger.warning(f"Timeout, retrying in 5s (attempt {attempt + 1}/{retries})")
                    time.sleep(5)
                    continue
                else:
                    return None
                    
            except requests.exceptions.RequestException as e:
                self.status = ConnectionStatus.FAILED
                self.last_error = f"Request error: {str(e)}"
                self.last_error_time = datetime.now()
                
                if attempt < retries:
                    wait_time = 2 ** attempt
                    self.logger.warning(f"Request error, retrying in {wait_time}s: {str(e)}")
                    time.sleep(wait_time)
                    continue
                else:
                    return None
        
        return None
    
    def test_connection(self) -> bool:
        """Test API connection."""
        try:
            # Override in subclasses with specific endpoint
            response = self._make_request("ping", retries=1)
            return response is not None
        except Exception as e:
            self.status = ConnectionStatus.FAILED
            self.last_error = f"Connection test failed: {str(e)}"
            self.last_error_time = datetime.now()
            return False
    
    def get_symbols(self) -> Optional[List[Dict[str, Any]]]:
        """Get trading symbols. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement get_symbols method")
    
    def get_klines(self, symbol: str, interval: str, limit: int = 1000, 
                   start_time: Optional[int] = None, end_time: Optional[int] = None) -> Optional[List[List]]:
        """Get OHLC kline data. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement get_klines method")
    
    def get_status_info(self) -> Dict[str, Any]:
        """Get current connection status information."""
        return {
            'name': self.name,
            'status': self.status.value,
            'last_request_time': self.last_request_time,
            'last_error': self.last_error,
            'last_error_time': self.last_error_time.isoformat() if self.last_error_time else None,
            'request_count': self.request_count,
            'success_count': self.success_count,
            'success_rate': (self.success_count / self.request_count * 100) if self.request_count > 0 else 0
        }