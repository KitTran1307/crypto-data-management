"""
Symbol Data Manager tab - Combined symbol selection and data fetching functionality.
This tab combines the functionality from both Symbol Manager and Data Fetcher tabs
for a more streamlined user experience.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, date

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QLabel, QLineEdit, QComboBox, QCheckBox, QGroupBox,
    QSplitter, QTextEdit, QProgressBar, QMessageBox, QSpinBox, 
    QDateEdit, QRadioButton, QButtonGroup
)
from PySide6.QtCore import Qt, Signal, QTimer, QDate
from PySide6.QtGui import QFont

from core.symbol_manager import SymbolManager
from core.data_fetcher import DataFetcher
from storage.storage_manager import StorageManager, StorageFormat


class SymbolDataManagerTab(QWidget):
    """Combined tab for symbol management and data fetching."""
    
    def __init__(self, symbol_manager: SymbolManager, data_fetcher: DataFetcher, 
                 storage_manager: StorageManager):
        """
        Initialize symbol data manager tab.
        
        Args:
            symbol_manager: Symbol manager instance
            data_fetcher: Data fetcher instance
            storage_manager: Storage manager instance
        """
        super().__init__()
        
        self.symbol_manager = symbol_manager
        self.data_fetcher = data_fetcher
        self.storage_manager = storage_manager
        self.logger = logging.getLogger("symbol_data_manager_tab")
        
        self.selected_symbols = []
        
        # Setup debouncing timer for performance
        self.update_timer = QTimer()
        self.update_timer.setSingleShot(True)
        self.update_timer.timeout.connect(self._delayed_update_selected_symbols)
        
        self._setup_ui()
        self._connect_signals()
        self._load_cached_symbols()
    
    def _setup_ui(self):
        """Setup user interface."""
        layout = QVBoxLayout(self)
        
        # Title
        title_label = QLabel("Symbol Selection & Data Fetching")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title_label)
        
        # Main splitter (horizontal)
        main_splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(main_splitter)
        
        # Left side - Symbol selection
        self._setup_symbol_selection(main_splitter)
        
        # Right side - Data fetching
        self._setup_data_fetching(main_splitter)
        
        # Set splitter proportions (60% symbols, 40% data fetching)
        main_splitter.setSizes([600, 400])
    
    def _setup_symbol_selection(self, parent_splitter):
        """Setup symbol selection panel."""
        symbol_widget = QWidget()
        symbol_layout = QVBoxLayout(symbol_widget)
        
        # Symbol control panel
        control_group = QGroupBox("Symbol Control")
        control_layout = QHBoxLayout(control_group)
        
        # Refresh button
        self.refresh_button = QPushButton("🔄 Refresh Symbols")
        self.refresh_button.setToolTip("Refresh symbols from all exchanges")
        self.refresh_button.clicked.connect(self._refresh_symbols)
        control_layout.addWidget(self.refresh_button)
        
        # Exchange filter
        control_layout.addWidget(QLabel("Exchange:"))
        self.exchange_combo = QComboBox()
        self.exchange_combo.addItems(["All", "Bybit", "Binance"])
        self.exchange_combo.setToolTip("Filter symbols by exchange")
        self.exchange_combo.currentTextChanged.connect(self._filter_symbols)
        control_layout.addWidget(self.exchange_combo)
        
        # Symbol type filter
        control_layout.addWidget(QLabel("Type:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["All", "Spot", "Futures"])
        self.type_combo.setToolTip("Filter symbols by type")
        self.type_combo.currentTextChanged.connect(self._filter_symbols)
        control_layout.addWidget(self.type_combo)
        
        control_layout.addStretch()
        
        # Search box
        control_layout.addWidget(QLabel("Search:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search symbols...")
        self.search_edit.setToolTip("Search symbols by name")
        self.search_edit.textChanged.connect(self._filter_symbols)
        control_layout.addWidget(self.search_edit)
        
        symbol_layout.addWidget(control_group)
        
        # Symbol tree
        tree_group = QGroupBox("Available Symbols")
        tree_layout = QVBoxLayout(tree_group)
        
        self.symbol_tree = QTreeWidget()
        self.symbol_tree.setHeaderLabels(["Symbol", "Exchange", "Type", "Base", "Quote"])
        self.symbol_tree.setToolTip("Select symbols for data fetching")
        self.symbol_tree.itemChanged.connect(self._on_item_changed)
        tree_layout.addWidget(self.symbol_tree)
        
        # Selection buttons
        button_layout = QHBoxLayout()
        
        select_all_button = QPushButton("Select All Visible")
        select_all_button.setToolTip("Select all visible symbols")
        select_all_button.clicked.connect(self._select_all_visible)
        button_layout.addWidget(select_all_button)
        
        clear_selection_button = QPushButton("Clear Selection")
        clear_selection_button.setToolTip("Clear all selections")
        clear_selection_button.clicked.connect(self._clear_selection)
        button_layout.addWidget(clear_selection_button)
        
        button_layout.addStretch()
        
        tree_layout.addLayout(button_layout)
        symbol_layout.addWidget(tree_group)
        
        # Selection info
        self.selection_info = QTextEdit()
        self.selection_info.setMaximumHeight(100)
        self.selection_info.setFont(QFont("Consolas", 9))
        self.selection_info.setPlaceholderText("No symbols selected. Select symbols from the tree above.")
        self.selection_info.setReadOnly(True)
        symbol_layout.addWidget(self.selection_info)
        
        parent_splitter.addWidget(symbol_widget)
    
    def _setup_data_fetching(self, parent_splitter):
        """Setup data fetching panel."""
        fetch_widget = QWidget()
        fetch_layout = QVBoxLayout(fetch_widget)
        
        # Fetch configuration
        config_group = QGroupBox("Fetch Configuration")
        config_layout = QVBoxLayout(config_group)
        
        # Exchange selection
        exchange_layout = QHBoxLayout()
        exchange_layout.addWidget(QLabel("Exchange:"))
        self.fetch_exchange_combo = QComboBox()
        self.fetch_exchange_combo.addItems(["Auto (from symbols)", "Bybit", "Binance"])
        self.fetch_exchange_combo.setToolTip("Select exchange to fetch data from")
        exchange_layout.addWidget(self.fetch_exchange_combo)
        exchange_layout.addStretch()
        config_layout.addLayout(exchange_layout)
        
        # Timeframe selection
        timeframe_layout = QHBoxLayout()
        timeframe_layout.addWidget(QLabel("Timeframe:"))
        self.timeframe_combo = QComboBox()
        self.timeframe_combo.addItems(["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"])
        self.timeframe_combo.setCurrentText("1h")
        self.timeframe_combo.setToolTip("Select OHLC data timeframe")
        timeframe_layout.addWidget(self.timeframe_combo)
        timeframe_layout.addStretch()
        config_layout.addLayout(timeframe_layout)
        
        # Date range
        date_layout = QHBoxLayout()
        date_layout.addWidget(QLabel("From:"))
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addDays(-30))
        self.start_date.setToolTip("Start date for data fetching")
        date_layout.addWidget(self.start_date)
        
        date_layout.addWidget(QLabel("To:"))
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        self.end_date.setToolTip("End date for data fetching")
        date_layout.addWidget(self.end_date)
        date_layout.addStretch()
        config_layout.addLayout(date_layout)
        
        # Limit
        limit_layout = QHBoxLayout()
        limit_layout.addWidget(QLabel("Limit:"))
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(1, 5000)
        self.limit_spin.setValue(1000)
        self.limit_spin.setToolTip("Maximum number of data points to fetch")
        limit_layout.addWidget(self.limit_spin)
        limit_layout.addStretch()
        config_layout.addLayout(limit_layout)
        
        # Storage format
        storage_layout = QHBoxLayout()
        storage_layout.addWidget(QLabel("Storage:"))
        self.storage_combo = QComboBox()
        self.storage_combo.addItems(["SQLite", "CSV", "Excel"])
        self.storage_combo.setToolTip("Select storage format for fetched data")
        storage_layout.addWidget(self.storage_combo)
        storage_layout.addStretch()
        config_layout.addLayout(storage_layout)
        
        fetch_layout.addWidget(config_group)
        
        # Action buttons
        action_layout = QHBoxLayout()
        
        self.fetch_button = QPushButton("🚀 Start Fetching")
        self.fetch_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.fetch_button.setToolTip("Start fetching OHLC data for selected symbols")
        self.fetch_button.clicked.connect(self._start_fetch)
        action_layout.addWidget(self.fetch_button)
        
        self.stop_button = QPushButton("⏹ Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.setToolTip("Stop current fetching operation")
        self.stop_button.clicked.connect(self._stop_fetch)
        action_layout.addWidget(self.stop_button)
        
        action_layout.addStretch()
        fetch_layout.addLayout(action_layout)
        
        # Progress
        progress_group = QGroupBox("Progress")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        progress_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Ready to fetch data")
        self.status_label.setStyleSheet("color: #666666; font-style: italic;")
        progress_layout.addWidget(self.status_label)
        
        fetch_layout.addWidget(progress_group)
        
        # Log output
        log_group = QGroupBox("Fetch Log")
        log_layout = QVBoxLayout(log_group)
        
        self.log_output = QTextEdit()
        self.log_output.setFont(QFont("Consolas", 9))
        self.log_output.setMaximumHeight(200)
        self.log_output.setReadOnly(True)
        log_layout.addWidget(self.log_output)
        
        # Log control
        log_control_layout = QHBoxLayout()
        
        clear_log_button = QPushButton("Clear Log")
        clear_log_button.setToolTip("Clear the fetch log")
        clear_log_button.clicked.connect(self.log_output.clear)
        log_control_layout.addWidget(clear_log_button)
        
        log_control_layout.addStretch()
        
        log_layout.addLayout(log_control_layout)
        fetch_layout.addWidget(log_group)
        
        parent_splitter.addWidget(fetch_widget)
    
    def _connect_signals(self):
        """Connect signals."""
        # Symbol manager signals
        self.symbol_manager.symbols_updated.connect(self._on_symbols_updated)
        self.symbol_manager.symbols_error.connect(self._on_symbols_error)
        
        # Data fetcher signals
        self.data_fetcher.fetch_started.connect(self._on_fetch_started)
        self.data_fetcher.fetch_progress.connect(self._on_fetch_progress)
        self.data_fetcher.fetch_completed.connect(self._on_fetch_completed)
        self.data_fetcher.fetch_error.connect(self._on_fetch_error)
        self.data_fetcher.symbol_completed.connect(self._on_symbol_completed)
        self.data_fetcher.data_received.connect(self._on_data_received)
    
    # Symbol Management Methods
    def _load_cached_symbols(self):
        """Load cached symbols from symbol manager."""
        try:
            all_symbols = {}
            
            # Get cached symbols for each exchange
            for exchange in ["Bybit", "Binance"]:
                spot_symbols = self.symbol_manager.get_cached_symbols(exchange, "spot")
                futures_symbols = self.symbol_manager.get_cached_symbols(exchange, "futures")
                
                if spot_symbols or futures_symbols:
                    all_symbols[exchange] = {
                        "spot": spot_symbols or [],
                        "futures": futures_symbols or []
                    }
            
            self._populate_symbol_tree(all_symbols)
            self._update_selection_info()
            
        except Exception as e:
            self.logger.error(f"Error loading cached symbols: {str(e)}")
    
    def _populate_symbol_tree(self, all_symbols: Dict[str, Dict[str, List[Dict]]]):
        """Populate symbol tree with symbols."""
        self.symbol_tree.clear()
        
        for exchange, symbol_types in all_symbols.items():
            if not any(symbol_types.values()):  # Skip if no symbols
                continue
                
            # Create exchange node
            exchange_item = QTreeWidgetItem(self.symbol_tree)
            exchange_item.setText(0, exchange)
            exchange_item.setFlags(exchange_item.flags() | Qt.ItemIsUserCheckable)
            exchange_item.setCheckState(0, Qt.Unchecked)
            
            for symbol_type, symbols in symbol_types.items():
                if not symbols:
                    continue
                
                # Create type node
                type_item = QTreeWidgetItem(exchange_item)
                type_item.setText(0, f"{symbol_type.title()} ({len(symbols)})")
                type_item.setFlags(type_item.flags() | Qt.ItemIsUserCheckable)
                type_item.setCheckState(0, Qt.Unchecked)
                
                # Add symbols
                for symbol in symbols[:100]:  # Limit to first 100 for performance
                    symbol_item = QTreeWidgetItem(type_item)
                    symbol_item.setText(0, symbol.get('symbol', 'Unknown'))
                    symbol_item.setText(1, exchange)
                    symbol_item.setText(2, symbol_type.title())
                    symbol_item.setText(3, symbol.get('baseAsset', symbol.get('baseCoin', 'Unknown')))
                    symbol_item.setText(4, symbol.get('quoteAsset', symbol.get('quoteCoin', 'Unknown')))
                    symbol_item.setFlags(symbol_item.flags() | Qt.ItemIsUserCheckable)
                    symbol_item.setCheckState(0, Qt.Unchecked)
                    
                    # Store symbol data
                    symbol_data = {
                        'symbol': symbol.get('symbol'),
                        'exchange': exchange,
                        'category': symbol_type,
                        'baseAsset': symbol.get('baseAsset', symbol.get('baseCoin')),
                        'quoteAsset': symbol.get('quoteAsset', symbol.get('quoteCoin')),
                        'raw_data': symbol
                    }
                    symbol_item.setData(0, Qt.UserRole, symbol_data)
    
    def _on_item_changed(self, item: QTreeWidgetItem, column: int):
        """Handle item check state changed."""
        if column == 0:  # Only handle checkbox column
            # Use debouncing to avoid too frequent updates
            self.update_timer.stop()
            self.update_timer.start(300)  # 300ms delay
    
    def _delayed_update_selected_symbols(self):
        """Delayed update of selected symbols with debouncing."""
        self._update_selected_symbols()
        self._update_selection_info()
        self._update_fetch_button_state()
    
    def _update_selected_symbols(self):
        """Update list of selected symbols."""
        self.selected_symbols = []
        
        # Iterate through tree to find checked items (optimized version)
        def collect_checked_symbols(item):
            try:
                if item.checkState(0) == Qt.Checked:
                    symbol_data = item.data(0, Qt.UserRole)
                    if symbol_data:  # This is a symbol item
                        self.selected_symbols.append(symbol_data)
                
                # Check children (limit recursion depth for performance)
                child_count = item.childCount()
                if child_count > 0 and child_count < 10000:  # Safety limit
                    for i in range(child_count):
                        child_item = item.child(i)
                        if child_item:
                            collect_checked_symbols(child_item)
            except Exception as e:
                self.logger.error(f"Error collecting symbols from item: {str(e)}")
        
        # Start from root with safety checks
        try:
            top_level_count = self.symbol_tree.topLevelItemCount()
            for i in range(min(top_level_count, 100)):  # Limit to prevent freezing
                item = self.symbol_tree.topLevelItem(i)
                if item:
                    collect_checked_symbols(item)
        except Exception as e:
            self.logger.error(f"Error updating selected symbols: {str(e)}")
    
    def _update_selection_info(self):
        """Update selection information display."""
        if not self.selected_symbols:
            info_text = "No symbols selected.\n\nSelect symbols from the tree above to fetch OHLC data."
        else:
            count = len(self.selected_symbols)
            exchanges = set(s.get('exchange', 'Unknown') for s in self.selected_symbols)
            types = set(s.get('category', 'Unknown') for s in self.selected_symbols)
            
            info_text = f"Selected: {count} symbols\n"
            info_text += f"Exchanges: {', '.join(sorted(exchanges))}\n"
            info_text += f"Types: {', '.join(sorted(types))}\n\n"
            
            # Show sample symbols
            sample_symbols = [s.get('symbol', 'Unknown') for s in self.selected_symbols[:5]]
            info_text += f"Sample: {', '.join(sample_symbols)}"
            if count > 5:
                info_text += f" (+{count-5} more)"
        
        self.selection_info.setText(info_text)
    
    def _update_fetch_button_state(self):
        """Update fetch button enabled state."""
        has_symbols = len(self.selected_symbols) > 0
        self.fetch_button.setEnabled(has_symbols)
        
        if not has_symbols:
            self.status_label.setText("Select symbols to enable fetching")
        else:
            self.status_label.setText(f"Ready to fetch data for {len(self.selected_symbols)} symbols")
    
    def _refresh_symbols(self):
        """Refresh symbols from all exchanges."""
        self.refresh_button.setEnabled(False)
        self.refresh_button.setText("Refreshing...")
        self.symbol_manager.refresh_all_symbols()
    
    def _filter_symbols(self):
        """Filter symbols based on current filter settings."""
        # Implement filtering logic here
        pass
    
    def _select_all_visible(self):
        """Select all visible symbols."""
        def set_all_checked(item, state):
            if item.flags() & Qt.ItemIsUserCheckable:
                item.setCheckState(0, state)
            for i in range(item.childCount()):
                set_all_checked(item.child(i), state)
        
        for i in range(self.symbol_tree.topLevelItemCount()):
            item = self.symbol_tree.topLevelItem(i)
            set_all_checked(item, Qt.Checked)
    
    def _clear_selection(self):
        """Clear all symbol selections."""
        def set_all_unchecked(item):
            if item.flags() & Qt.ItemIsUserCheckable:
                item.setCheckState(0, Qt.Unchecked)
            for i in range(item.childCount()):
                set_all_unchecked(item.child(i))
        
        for i in range(self.symbol_tree.topLevelItemCount()):
            item = self.symbol_tree.topLevelItem(i)
            set_all_unchecked(item)
    
    # Data Fetching Methods
    def _start_fetch(self):
        """Start data fetching for selected symbols."""
        if not self.selected_symbols:
            QMessageBox.warning(self, "No Symbols", "Please select symbols to fetch data for.")
            return
        
        try:
            # Prepare fetch configuration
            config = {
                'symbols': self.selected_symbols,
                'timeframe': self.timeframe_combo.currentText(),
                'start_date': self.start_date.date().toPython(),
                'end_date': self.end_date.date().toPython(),
                'limit': self.limit_spin.value(),
                'exchange': self.fetch_exchange_combo.currentText(),
                'storage_format': self.storage_combo.currentText().lower()
            }
            
            # Set storage format
            format_map = {
                'sqlite': StorageFormat.SQLITE,
                'csv': StorageFormat.CSV,
                'excel': StorageFormat.XLSM
            }
            self.storage_manager.set_default_format(format_map.get(config['storage_format'], StorageFormat.SQLITE))
            
            # Start fetching
            self.data_fetcher.start_fetch(
                symbols=config['symbols'],
                interval=config['timeframe'],
                limit=config['limit'],
                storage_format=format_map.get(config['storage_format'], StorageFormat.SQLITE)
            )
            
        except Exception as e:
            self.logger.error(f"Error starting fetch: {str(e)}")
            QMessageBox.critical(self, "Fetch Error", f"Failed to start data fetching:\n{str(e)}")
    
    def _stop_fetch(self):
        """Stop current data fetching."""
        self.data_fetcher.stop_fetch()
    
    # Signal Handlers
    def _on_symbols_updated(self, exchange: str, symbol_type: str, count: int):
        """Handle symbols updated signal."""
        self.refresh_button.setEnabled(True)
        self.refresh_button.setText("🔄 Refresh Symbols")
        self._load_cached_symbols()
    
    def _on_symbols_error(self, exchange: str, symbol_type: str, error: str):
        """Handle symbols error signal."""
        self.refresh_button.setEnabled(True)
        self.refresh_button.setText("🔄 Refresh Symbols")
        self.logger.error(f"Symbol error - {exchange} {symbol_type}: {error}")
    
    def _on_fetch_started(self, total_symbols: int):
        """Handle fetch started signal."""
        self.fetch_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(total_symbols)
        self.progress_bar.setValue(0)
        self.status_label.setText(f"Fetching data for {total_symbols} symbols...")
        self.log_output.append(f"[{datetime.now().strftime('%H:%M:%S')}] Started fetching data for {total_symbols} symbols")
    
    def _on_fetch_progress(self, completed: int, total: int, current_symbol: str):
        """Handle fetch progress signal."""
        self.progress_bar.setValue(completed)
        self.status_label.setText(f"Fetching {current_symbol} ({completed}/{total})")
    
    def _on_fetch_completed(self, success_count: int, total_symbols: int):
        """Handle fetch completed signal."""
        self.fetch_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        error_count = total_symbols - success_count
        self.status_label.setText(f"Completed: {success_count} success, {error_count} errors")
        self.log_output.append(f"[{datetime.now().strftime('%H:%M:%S')}] Fetch completed: {success_count}/{total_symbols} successful")
    
    def _on_fetch_error(self, symbol: str, error: str):
        """Handle fetch error signal."""
        self.log_output.append(f"[{datetime.now().strftime('%H:%M:%S')}] ERROR {symbol}: {error}")
    
    def _on_symbol_completed(self, symbol: str, success: bool):
        """Handle symbol completed signal."""
        if success:
            self.log_output.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✓ {symbol}: Data fetched successfully")
        else:
            self.log_output.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✗ {symbol}: Failed to fetch data")
    
    def _on_data_received(self, symbol: str, data_count: int):
        """Handle data received signal."""
        self.log_output.append(f"[{datetime.now().strftime('%H:%M:%S')}] {symbol}: Received {data_count} data points")