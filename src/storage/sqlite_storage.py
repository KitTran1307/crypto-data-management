"""
SQLite storage handler for OHLC data with database management and indexing.
"""

import os
import sqlite3
import logging
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
from datetime import datetime
from .base_storage import BaseStorageHandler


class SQLiteStorageHandler(BaseStorageHandler):
    """SQLite storage handler with optimized database structure."""
    
    def __init__(self, data_dir: str = "data", db_name: str = "ohlc_data.db"):
        """
        Initialize SQLite storage handler.
        
        Args:
            data_dir: Base data directory
            db_name: Database filename
        """
        super().__init__(data_dir)
        
        self.db_path = os.path.join(self.ohlc_dir, db_name)
        self.db_name = db_name
        
        # Initialize database
        self._init_database()
    
    def get_file_extension(self) -> str:
        """Get file extension for SQLite format."""
        return "db"
    
    def _init_database(self):
        """Initialize database tables and indexes."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create main OHLC data table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS ohlc_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        symbol TEXT NOT NULL,
                        exchange TEXT NOT NULL,
                        symbol_type TEXT NOT NULL,
                        interval_type TEXT NOT NULL,
                        timestamp INTEGER NOT NULL,
                        open REAL NOT NULL,
                        high REAL NOT NULL,
                        low REAL NOT NULL,
                        close REAL NOT NULL,
                        volume REAL NOT NULL,
                        datetime TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(symbol, exchange, symbol_type, interval_type, timestamp)
                    )
                ''')
                
                # Create indexes for fast queries
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_symbol_exchange_type_interval 
                    ON ohlc_data(symbol, exchange, symbol_type, interval_type)
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_timestamp 
                    ON ohlc_data(timestamp)
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_datetime 
                    ON ohlc_data(datetime)
                ''')
                
                # Create metadata table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS data_metadata (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        symbol TEXT NOT NULL,
                        exchange TEXT NOT NULL,
                        symbol_type TEXT NOT NULL,
                        interval_type TEXT NOT NULL,
                        record_count INTEGER NOT NULL,
                        first_timestamp INTEGER,
                        last_timestamp INTEGER,
                        first_datetime TEXT,
                        last_datetime TEXT,
                        last_updated TEXT DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(symbol, exchange, symbol_type, interval_type)
                    )
                ''')
                
                conn.commit()
                self.logger.info(f"Database initialized: {self.db_path}")
                
        except Exception as e:
            self.logger.error(f"Error initializing database: {str(e)}")
            raise
    
    def _update_metadata(self, symbol: str, exchange: str, symbol_type: str, interval: str):
        """Update metadata table with current data statistics."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get data statistics
                cursor.execute('''
                    SELECT 
                        COUNT(*) as record_count,
                        MIN(timestamp) as first_timestamp,
                        MAX(timestamp) as last_timestamp,
                        MIN(datetime) as first_datetime,
                        MAX(datetime) as last_datetime
                    FROM ohlc_data 
                    WHERE symbol = ? AND exchange = ? AND symbol_type = ? AND interval_type = ?
                ''', (symbol, exchange, symbol_type, interval))
                
                stats = cursor.fetchone()
                
                if stats and stats[0] > 0:
                    # Insert or update metadata
                    cursor.execute('''
                        INSERT OR REPLACE INTO data_metadata 
                        (symbol, exchange, symbol_type, interval_type, record_count, 
                         first_timestamp, last_timestamp, first_datetime, last_datetime, last_updated)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (symbol, exchange, symbol_type, interval, stats[0], stats[1], stats[2], 
                          stats[3], stats[4], datetime.now().isoformat()))
                
                conn.commit()
                
        except Exception as e:
            self.logger.warning(f"Error updating metadata: {str(e)}")
    
    def store_data(self, symbol: str, exchange: str, interval: str, klines: List[List],
                   symbol_type: str = "spot", mode: str = "overwrite") -> bool:
        """
        Store OHLC data in SQLite database.
        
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
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Handle overwrite mode
                if mode == "overwrite":
                    cursor.execute('''
                        DELETE FROM ohlc_data 
                        WHERE symbol = ? AND exchange = ? AND symbol_type = ? AND interval_type = ?
                    ''', (symbol, exchange, symbol_type, interval))
                
                # Prepare data for insertion
                insert_data = []
                for kline in klines:
                    timestamp, open_price, high, low, close_price, volume = kline[:6]
                    datetime_str = pd.to_datetime(timestamp, unit='ms').strftime('%Y-%m-%d %H:%M:%S')
                    
                    insert_data.append((
                        symbol, exchange, symbol_type, interval,
                        int(timestamp), float(open_price), float(high), 
                        float(low), float(close_price), float(volume),
                        datetime_str
                    ))
                
                # Batch insert with conflict resolution
                if mode == "append":
                    # Use INSERT OR IGNORE to skip duplicates
                    cursor.executemany('''
                        INSERT OR IGNORE INTO ohlc_data 
                        (symbol, exchange, symbol_type, interval_type, timestamp, 
                         open, high, low, close, volume, datetime)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', insert_data)
                else:
                    # Use regular INSERT for overwrite mode
                    cursor.executemany('''
                        INSERT INTO ohlc_data 
                        (symbol, exchange, symbol_type, interval_type, timestamp, 
                         open, high, low, close, volume, datetime)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', insert_data)
                
                inserted_rows = cursor.rowcount
                conn.commit()
                
                # Update metadata
                self._update_metadata(symbol, exchange, symbol_type, interval)
                
                self.logger.info(f"Stored {inserted_rows} records for {symbol} in database")
                return True
                
        except Exception as e:
            self.logger.error(f"Error storing SQLite data for {symbol}: {str(e)}")
            return False
    
    def load_data(self, symbol: str, exchange: str, interval: str, 
                  symbol_type: str = "spot", start_time: Optional[int] = None,
                  end_time: Optional[int] = None) -> Optional[pd.DataFrame]:
        """
        Load OHLC data from SQLite database.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            start_time: Optional start timestamp filter
            end_time: Optional end timestamp filter
            
        Returns:
            Pandas DataFrame with OHLC data or None if not found
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Build query
                query = '''
                    SELECT timestamp, open, high, low, close, volume, datetime
                    FROM ohlc_data 
                    WHERE symbol = ? AND exchange = ? AND symbol_type = ? AND interval_type = ?
                '''
                params = [symbol, exchange, symbol_type, interval]
                
                # Add time filters if provided
                if start_time is not None:
                    query += ' AND timestamp >= ?'
                    params.append(start_time)
                
                if end_time is not None:
                    query += ' AND timestamp <= ?'
                    params.append(end_time)
                
                query += ' ORDER BY timestamp ASC'
                
                # Execute query
                df = pd.read_sql_query(query, conn, params=params)
                
                if df.empty:
                    return None
                
                # Set timestamp as index
                df.set_index('timestamp', inplace=True)
                
                # Ensure proper data types
                df['open'] = df['open'].astype(float)
                df['high'] = df['high'].astype(float)
                df['low'] = df['low'].astype(float)
                df['close'] = df['close'].astype(float)
                df['volume'] = df['volume'].astype(float)
                
                # Convert datetime column
                df['datetime'] = pd.to_datetime(df['datetime'])
                
                self.logger.debug(f"Loaded {len(df)} records from database for {symbol}")
                return df
                
        except Exception as e:
            self.logger.error(f"Error loading SQLite data for {symbol}: {str(e)}")
            return None
    
    def data_exists(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Check if SQLite data exists.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            True if data exists, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT COUNT(*) FROM ohlc_data 
                    WHERE symbol = ? AND exchange = ? AND symbol_type = ? AND interval_type = ?
                ''', (symbol, exchange, symbol_type, interval))
                
                count = cursor.fetchone()[0]
                return count > 0
                
        except Exception as e:
            self.logger.error(f"Error checking data existence for {symbol}: {str(e)}")
            return False
    
    def get_data_info(self, symbol: str, exchange: str, interval: str, 
                      symbol_type: str = "spot") -> Optional[Dict[str, Any]]:
        """
        Get information about stored SQLite data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            Dictionary with data information or None if not found
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get metadata
                cursor.execute('''
                    SELECT record_count, first_timestamp, last_timestamp, 
                           first_datetime, last_datetime, last_updated
                    FROM data_metadata 
                    WHERE symbol = ? AND exchange = ? AND symbol_type = ? AND interval_type = ?
                ''', (symbol, exchange, symbol_type, interval))
                
                metadata = cursor.fetchone()
                
                if not metadata:
                    return None
                
                # Get database file size
                db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
                
                info = {
                    'symbol': symbol,
                    'exchange': exchange,
                    'interval': interval,
                    'symbol_type': symbol_type,
                    'format': 'SQLite Database',
                    'file_path': self.db_path,
                    'file_size': db_size,
                    'file_size_mb': round(db_size / (1024 * 1024), 2),
                    'data_count': metadata[0],
                    'start_date': pd.to_datetime(metadata[1], unit='ms') if metadata[1] else None,
                    'end_date': pd.to_datetime(metadata[2], unit='ms') if metadata[2] else None,
                    'first_datetime': metadata[3],
                    'last_datetime': metadata[4],
                    'last_updated': metadata[5]
                }
                
                return info
                
        except Exception as e:
            self.logger.error(f"Error getting SQLite data info for {symbol}: {str(e)}")
            return None
    
    def delete_data(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Delete stored SQLite data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Delete data
                cursor.execute('''
                    DELETE FROM ohlc_data 
                    WHERE symbol = ? AND exchange = ? AND symbol_type = ? AND interval_type = ?
                ''', (symbol, exchange, symbol_type, interval))
                
                deleted_rows = cursor.rowcount
                
                # Delete metadata
                cursor.execute('''
                    DELETE FROM data_metadata 
                    WHERE symbol = ? AND exchange = ? AND symbol_type = ? AND interval_type = ?
                ''', (symbol, exchange, symbol_type, interval))
                
                conn.commit()
                
                self.logger.info(f"Deleted {deleted_rows} records for {symbol} from database")
                return deleted_rows > 0
                
        except Exception as e:
            self.logger.error(f"Error deleting SQLite data for {symbol}: {str(e)}")
            return False
    
    def get_all_stored_symbols(self) -> List[Dict[str, Any]]:
        """Get list of all symbols with stored data."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = '''
                    SELECT DISTINCT symbol, exchange, symbol_type, interval_type,
                           MAX(record_count) as record_count
                    FROM data_metadata 
                    GROUP BY symbol, exchange, symbol_type, interval_type
                    ORDER BY symbol, exchange, symbol_type, interval_type
                '''
                
                df = pd.read_sql_query(query, conn)
                
                return df.to_dict('records')
                
        except Exception as e:
            self.logger.error(f"Error getting stored symbols: {str(e)}")
            return []
    
    def vacuum_database(self) -> bool:
        """Optimize database by running VACUUM command."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('VACUUM')
                conn.commit()
            
            self.logger.info("Database vacuum completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Error running database vacuum: {str(e)}")
            return False