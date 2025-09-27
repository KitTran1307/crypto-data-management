"""
Excel (XLSM) storage handler for OHLC data with worksheet management.
"""

import os
from typing import List, Dict, Any, Optional
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import NamedStyle, Font, Alignment, Border, Side
from .base_storage import BaseStorageHandler


class XLSMStorageHandler(BaseStorageHandler):
    """Excel XLSM storage handler with formatting and multiple worksheets."""
    
    def __init__(self, data_dir: str = "data", single_file_per_symbol: bool = True):
        """
        Initialize XLSM storage handler.
        
        Args:
            data_dir: Base data directory
            single_file_per_symbol: If True, create one file per symbol with multiple sheets for intervals
        """
        super().__init__(data_dir)
        self.single_file_per_symbol = single_file_per_symbol
    
    def get_file_extension(self) -> str:
        """Get file extension for XLSM format."""
        return "xlsm"
    
    def _get_file_path(self, symbol: str, exchange: str, interval: str, symbol_type: str = "spot") -> str:
        """
        Get file path for Excel storage.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            File path for Excel file
        """
        # Create directory structure
        dir_path = os.path.join(self.ohlc_dir, exchange.lower(), symbol_type)
        os.makedirs(dir_path, exist_ok=True)
        
        if self.single_file_per_symbol:
            # One file per symbol, intervals as worksheets
            filename = f"{symbol}.xlsm"
        else:
            # One file per symbol-interval combination
            filename = f"{symbol}_{interval}.xlsm"
        
        return os.path.join(dir_path, filename)
    
    def _get_worksheet_name(self, interval: str) -> str:
        """Get worksheet name for given interval."""
        return f"{interval}_data"
    
    def _setup_worksheet_formatting(self, worksheet, df: pd.DataFrame):
        """Apply formatting to worksheet."""
        try:
            # Define styles
            header_style = NamedStyle(name="header")
            header_style.font = Font(bold=True, color="FFFFFF")
            header_style.alignment = Alignment(horizontal="center")
            
            # Apply header style
            for col_num, column_title in enumerate(df.columns, 1):
                cell = worksheet.cell(row=1, column=col_num + 1)  # +1 because index takes first column
                cell.style = header_style
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
                worksheet.column_dimensions[column_letter].width = adjusted_width
            
        except Exception as e:
            self.logger.warning(f"Error applying worksheet formatting: {str(e)}")
    
    def store_data(self, symbol: str, exchange: str, interval: str, klines: List[List],
                   symbol_type: str = "spot", mode: str = "overwrite") -> bool:
        """
        Store OHLC data in Excel format.
        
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
            worksheet_name = self._get_worksheet_name(interval)
            
            # Handle existing file
            if os.path.exists(file_path):
                try:
                    workbook = load_workbook(file_path)
                except Exception as e:
                    self.logger.warning(f"Error loading existing Excel file, creating new: {str(e)}")
                    workbook = Workbook()
                    # Remove default sheet
                    if 'Sheet' in workbook.sheetnames:
                        workbook.remove(workbook['Sheet'])
            else:
                workbook = Workbook()
                # Remove default sheet
                if 'Sheet' in workbook.sheetnames:
                    workbook.remove(workbook['Sheet'])
            
            # Handle append mode
            if mode == "append" and worksheet_name in workbook.sheetnames:
                existing_df = self.load_data(symbol, exchange, interval, symbol_type)
                
                if existing_df is not None:
                    # Combine data and remove duplicates
                    combined_df = pd.concat([existing_df, df])
                    combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
                    combined_df.sort_index(inplace=True)
                    df = combined_df
                
                # Remove existing worksheet
                workbook.remove(workbook[worksheet_name])
            
            # Create or update worksheet
            worksheet = workbook.create_sheet(title=worksheet_name)
            
            # Write data to worksheet
            for r in dataframe_to_rows(df, index=True, header=True):
                worksheet.append(r)
            
            # Apply formatting
            self._setup_worksheet_formatting(worksheet, df)
            
            # Add metadata sheet if it doesn't exist
            if 'Metadata' not in workbook.sheetnames:
                metadata_sheet = workbook.create_sheet(title='Metadata')
                metadata_sheet['A1'] = 'Symbol'
                metadata_sheet['B1'] = symbol
                metadata_sheet['A2'] = 'Exchange'
                metadata_sheet['B2'] = exchange
                metadata_sheet['A3'] = 'Symbol Type'
                metadata_sheet['B3'] = symbol_type
                metadata_sheet['A4'] = 'Last Updated'
                metadata_sheet['B4'] = pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Save workbook
            workbook.save(file_path)
            
            self.logger.info(f"Saved {len(df)} records to {file_path} (sheet: {worksheet_name})")
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing Excel data for {symbol}: {str(e)}")
            return False
    
    def load_data(self, symbol: str, exchange: str, interval: str, 
                  symbol_type: str = "spot") -> Optional[pd.DataFrame]:
        """
        Load OHLC data from Excel format.
        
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
            
            if not os.path.exists(file_path):
                return None
            
            worksheet_name = self._get_worksheet_name(interval)
            
            # Load workbook
            workbook = load_workbook(file_path, data_only=True)
            
            if worksheet_name not in workbook.sheetnames:
                return None
            
            # Read data from specific worksheet
            df = pd.read_excel(file_path, sheet_name=worksheet_name, index_col=0, engine='openpyxl')
            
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
            
            self.logger.debug(f"Loaded {len(df)} records from {file_path} (sheet: {worksheet_name})")
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading Excel data for {symbol}: {str(e)}")
            return None
    
    def data_exists(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Check if Excel data exists.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            True if data exists, False otherwise
        """
        try:
            file_path = self._get_file_path(symbol, exchange, interval, symbol_type)
            
            if not os.path.exists(file_path):
                return False
            
            worksheet_name = self._get_worksheet_name(interval)
            workbook = load_workbook(file_path, read_only=True)
            
            return worksheet_name in workbook.sheetnames
            
        except Exception:
            return False
    
    def get_available_intervals(self, symbol: str, exchange: str, symbol_type: str = "spot") -> List[str]:
        """
        Get list of available intervals for a symbol.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            List of available intervals
        """
        try:
            file_path = self._get_file_path(symbol, exchange, "1d", symbol_type)  # Dummy interval
            
            if not os.path.exists(file_path):
                return []
            
            workbook = load_workbook(file_path, read_only=True)
            intervals = []
            
            for sheet_name in workbook.sheetnames:
                if sheet_name.endswith('_data'):
                    interval = sheet_name.replace('_data', '')
                    intervals.append(interval)
            
            return intervals
            
        except Exception as e:
            self.logger.error(f"Error getting available intervals for {symbol}: {str(e)}")
            return []
    
    def get_data_info(self, symbol: str, exchange: str, interval: str, 
                      symbol_type: str = "spot") -> Optional[Dict[str, Any]]:
        """
        Get information about stored Excel data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            interval: Time interval
            symbol_type: Symbol type (spot/futures)
            
        Returns:
            Dictionary with data information or None if not found
        """
        try:
            info = super().get_data_info(symbol, exchange, interval, symbol_type)
            
            if info:
                # Add Excel specific info
                info['format'] = 'Excel (XLSM)'
                info['worksheet_name'] = self._get_worksheet_name(interval)
                info['available_intervals'] = self.get_available_intervals(symbol, exchange, symbol_type)
            
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting Excel data info for {symbol}: {str(e)}")
            return None
    
    def delete_data(self, symbol: str, exchange: str, interval: str, 
                    symbol_type: str = "spot") -> bool:
        """
        Delete stored Excel data (worksheet or entire file).
        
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
            
            if not os.path.exists(file_path):
                self.logger.warning(f"Excel file not found: {file_path}")
                return False
            
            if self.single_file_per_symbol:
                # Remove specific worksheet
                worksheet_name = self._get_worksheet_name(interval)
                workbook = load_workbook(file_path)
                
                if worksheet_name in workbook.sheetnames:
                    workbook.remove(workbook[worksheet_name])
                    
                    # If no data worksheets left, delete entire file
                    data_sheets = [s for s in workbook.sheetnames if s.endswith('_data')]
                    if not data_sheets:
                        os.remove(file_path)
                        self.logger.info(f"Deleted Excel file: {file_path}")
                    else:
                        workbook.save(file_path)
                        self.logger.info(f"Deleted worksheet {worksheet_name} from {file_path}")
                    
                    return True
                else:
                    self.logger.warning(f"Worksheet {worksheet_name} not found in {file_path}")
                    return False
            else:
                # Delete entire file
                os.remove(file_path)
                self.logger.info(f"Deleted Excel file: {file_path}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error deleting Excel data for {symbol}: {str(e)}")
            return False