"""
CSV storage handler for OHLC data with compression support.
"""

import os
import gzip
import shutil
from typing import List, Dict, Any, Optional
import pandas as pd
from .base_storage import BaseStorageHandler


class CSVStorageHandler(BaseStorageHandler):
    """CSV storage handler with optional compression."""
    
    def __init__(self, data_dir: str = "data", compress_large_files: bool = True, 
                 compression_threshold_mb: float = 1.0):
        """
        Initialize CSV storage handler.
        
        Args:
            data_dir: Base data directory
            compress_large_files: Whether to compress large files
            compression_threshold_mb: Size threshold for compression in MB
        """
        super().__init__(data_dir)
        
        self.compress_large_files = compress_large_files
        self.compression_threshold_mb = compression_threshold_mb
        self.compression_threshold_bytes = compression_threshold_mb * 1024 * 1024
    
    def get_file_extension(self) -> str:
        """Get file extension for CSV format."""
        return "csv"
    
    def _should_compress(self, file_path: str) -> bool:
        """Check if file should be compressed based on size."""
        if not self.compress_large_files:
            return False
        
        try:
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                return file_size > self.compression_threshold_bytes
        except Exception:
            pass
        
        return False
    
    def _compress_file(self, file_path: str) -> bool:
        """Compress CSV file using gzip."""
        try:
            compressed_path = file_path + '.gz'
            
            with open(file_path, 'rb') as f_in:
                with gzip.open(compressed_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove original file
            os.remove(file_path)
            
            self.logger.info(f"Compressed {file_path} to {compressed_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error compressing file {file_path}: {str(e)}")
            return False
    
    def _decompress_file(self, compressed_path: str, output_path: str) -> bool:
        """Decompress gzipped CSV file."""
        try:
            with gzip.open(compressed_path, 'rb') as f_in:
                with open(output_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error decompressing file {compressed_path}: {str(e)}")
            return False
    
    def _get_actual_file_path(self, base_path: str) -> Optional[str]:
        """Get actual file path, checking for compressed version."""
        if os.path.exists(base_path):
            return base_path
        elif os.path.exists(base_path + '.gz'):
            return base_path + '.gz'
        else:
            return None
    
    def store_data(self, symbol: str, exchange: str, interval: str, klines: List[List],
                   symbol_type: str = "spot", mode: str = "overwrite") -> bool:
        """
        Store OHLC data in CSV format.
        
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
        try:
            if not klines:
                self.logger.warning(f"No data to store for {symbol}")
                return False
            
            # Convert to DataFrame
            df = self._create_dataframe(klines)
            
            file_path = self._get_file_path(symbol, exchange, interval, symbol_type)
            actual_file_path = self._get_actual_file_path(file_path)
            
            if mode == "append" and actual_file_path:
                # Load existing data
                existing_df = self.load_data(symbol, exchange, interval, symbol_type)
                
                if existing_df is not None:
                    # Combine data and remove duplicates
                    combined_df = pd.concat([existing_df, df])
                    combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
                    combined_df.sort_index(inplace=True)
                    df = combined_df
            
            # Save to CSV
            df.to_csv(file_path, index=True, float_format='%.8f')
            
            self.logger.info(f"Saved {len(df)} records to {file_path}")
            
            # Compress if needed
            if self._should_compress(file_path):
                self._compress_file(file_path)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing CSV data for {symbol}: {str(e)}")
            return False
    
    def load_data(self, symbol: str, exchange: str, interval: str, 
                  symbol_type: str = "spot") -> Optional[pd.DataFrame]:
        """
        Load OHLC data from CSV format.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            Pandas DataFrame with OHLC data or None if not found
        """
        try:
            file_path = self._get_file_path(symbol, exchange, interval, symbol_type)
            actual_file_path = self._get_actual_file_path(file_path)
            
            if not actual_file_path:
                return None
            
            # Load data
            if actual_file_path.endswith('.gz'):
                # Compressed file
                df = pd.read_csv(actual_file_path, compression='gzip', index_col=0)
            else:
                # Regular file
                df = pd.read_csv(actual_file_path, index_col=0)
            
            # Ensure proper data types
            if not df.empty:
                df['open'] = df['open'].astype(float)
                df['high'] = df['high'].astype(float)
                df['low'] = df['low'].astype(float)
                df['close'] = df['close'].astype(float)
                df['volume'] = df['volume'].astype(float)
                
                # Ensure datetime column exists
                if 'datetime' not in df.columns:
                    df['datetime'] = pd.to_datetime(df.index, unit='ms')
            
            self.logger.debug(f"Loaded {len(df)} records from {actual_file_path}")
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading CSV data for {symbol}: {str(e)}")
            return None
    
    def data_exists(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Check if CSV data exists.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            True if data exists, False otherwise
        """
        file_path = self._get_file_path(symbol, exchange, interval, symbol_type)
        return self._get_actual_file_path(file_path) is not None
    
    def get_data_info(self, symbol: str, exchange: str, interval: str, 
                      symbol_type: str = "spot") -> Optional[Dict[str, Any]]:
        """
        Get information about stored CSV data.
        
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
            actual_file_path = self._get_actual_file_path(file_path)
            
            if not actual_file_path:
                return None
            
            # Get base info
            info = super().get_data_info(symbol, exchange, interval, symbol_type)
            
            if info:
                # Add CSV specific info
                info['file_path'] = actual_file_path
                info['is_compressed'] = actual_file_path.endswith('.gz')
                info['format'] = 'CSV'
                
                # Update file size for actual file
                if os.path.exists(actual_file_path):
                    file_size = os.path.getsize(actual_file_path)
                    info['file_size'] = file_size
                    info['file_size_mb'] = round(file_size / (1024 * 1024), 2)
            
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting CSV data info for {symbol}: {str(e)}")
            return None
    
    def delete_data(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Delete stored CSV data.
        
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
            actual_file_path = self._get_actual_file_path(file_path)
            
            if actual_file_path and os.path.exists(actual_file_path):
                os.remove(actual_file_path)
                self.logger.info(f"Deleted CSV data file: {actual_file_path}")
                return True
            else:
                self.logger.warning(f"CSV data file not found for {symbol}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error deleting CSV data for {symbol}: {str(e)}")
            return False