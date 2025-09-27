"""
Main window for Crypto Data Management application.
Provides tabbed interface for API status, symbol management, data fetching, and logs.
"""

import sys
import os
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from PySide6.QtWidgets import (
    QMainWindow, QTabWidget, QVBoxLayout, QHBoxLayout, QWidget, 
    QStatusBar, QMenuBar, QMenu, QMessageBox, QDialog,
    QLabel, QProgressBar, QSplitter
)
from PySide6.QtCore import Qt, QTimer, Signal, QSettings
from PySide6.QtGui import QIcon, QFont, QAction

# Import core components
from api.api_manager import APIManager
from core.symbol_manager import SymbolManager
from core.data_fetcher import DataFetcher
from core.config_manager import ConfigManager
from storage.storage_manager import StorageManager

# Import GUI tabs
from .tabs.api_status_tab import APIStatusTab
from .tabs.symbol_data_manager_tab import SymbolDataManagerTab
from .tabs.logs_tab import LogsTab

# Import dialogs
from .dialogs.error_dialog import ErrorDialog
from .dialogs.about_dialog import AboutDialog
from .dialogs.config_dialog import ConfigDialog


class CryptoDataMainWindow(QMainWindow):
    """Main application window with tabbed interface."""
    
    def __init__(self):
        """Initialize main window."""
        super().__init__()
        
        self.setWindowTitle("Crypto Data Management System v1.0.0")
        self.setMinimumSize(1200, 800)
        
        # Setup logging
        self._setup_logging()
        self.logger = logging.getLogger("main_window")
        
        # Initialize core components
        self._init_core_components()
        
        # Setup UI
        self._setup_ui()
        self._setup_menu_bar()
        self._setup_status_bar()
        self._connect_signals()
        
        # Load settings
        self._load_settings()
        
        # Auto-connect on startup
        QTimer.singleShot(1000, self._auto_connect)
        
        self.logger.info("Crypto Data Management System started")
    
    def _setup_logging(self):
        """Setup application logging."""
        # Create logs directory
        logs_dir = os.path.join(os.getcwd(), "logs")
        os.makedirs(logs_dir, exist_ok=True)
        
        # Setup root logger
        log_filename = os.path.join(logs_dir, f"app_{datetime.now().strftime('%Y%m%d')}.log")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_filename),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def _init_core_components(self):
        """Initialize core application components."""
        try:
            # Initialize managers
            self.config_manager = ConfigManager()
            self.api_manager = APIManager()
            self.storage_manager = StorageManager()
            self.symbol_manager = SymbolManager(self.api_manager)
            self.data_fetcher = DataFetcher(self.api_manager, self.storage_manager)
            
            self.logger.info("Core components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing core components: {str(e)}")
            self._show_critical_error("Initialization Error", 
                                    f"Failed to initialize core components:\n{str(e)}")
    
    def _setup_ui(self):
        """Setup main user interface."""
        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)
        
        # Create main splitter
        splitter = QSplitter(Qt.Vertical)
        splitter.setToolTip("Drag to resize the main content area and status bar")
        main_layout.addWidget(splitter)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.North)
        self.tab_widget.setMovable(True)
        self.tab_widget.setToolTip("Main application tabs - drag tabs to reorder them\n"
                                 "• API Status: Monitor exchange connection status\n"
                                 "• Symbol & Data Manager: Browse symbols and fetch OHLC data\n"
                                 "• Logs & Progress: View detailed operation logs")
        splitter.addWidget(self.tab_widget)
        
        # Initialize tabs
        self._create_tabs()
        
        # Set splitter proportions
        splitter.setSizes([700, 100])
    
    def _create_tabs(self):
        """Create and add all tabs to the tab widget."""
        try:
            # API Status Tab
            self.api_status_tab = APIStatusTab(self.api_manager)
            self.tab_widget.addTab(self.api_status_tab, "🔗 API Status")
            
            # Combined Symbol & Data Manager Tab
            self.symbol_data_manager_tab = SymbolDataManagerTab(
                self.symbol_manager,
                self.data_fetcher, 
                self.storage_manager
            )
            self.tab_widget.addTab(self.symbol_data_manager_tab, "� Symbol & Data Manager")
            
            # Logs Tab
            self.logs_tab = LogsTab()
            self.tab_widget.addTab(self.logs_tab, "📝 Logs & Progress")
            
            self.logger.info("All tabs created successfully")
            
        except Exception as e:
            self.logger.error(f"Error creating tabs: {str(e)}")
            self._show_critical_error("UI Error", f"Failed to create tabs:\n{str(e)}")
    
    def _setup_menu_bar(self):
        """Setup application menu bar."""
        menubar = self.menuBar()
        menubar.setToolTip("Main application menu - access configuration, tools, and help")
        
        # File Menu
        file_menu = menubar.addMenu("&File")
        file_menu.setToolTip("File operations and configuration management")
        
        # Export Config Action
        export_config_action = QAction("&Export Configuration", self)
        export_config_action.setStatusTip("Export current configuration to JSON file for backup or sharing")
        export_config_action.setToolTip("Save your current settings and preferences to a JSON file\n"
                                       "Useful for backing up settings or sharing configurations")
        export_config_action.triggered.connect(self._export_config)
        file_menu.addAction(export_config_action)
        
        # Import Config Action
        import_config_action = QAction("&Import Configuration", self)
        import_config_action.setStatusTip("Import configuration from JSON file")
        import_config_action.setToolTip("Load settings and preferences from a JSON configuration file\n"
                                       "Warning: This will overwrite your current settings")
        import_config_action.triggered.connect(self._import_config)
        file_menu.addAction(import_config_action)
        
        file_menu.addSeparator()
        
        # Exit Action
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.setStatusTip("Exit application safely")
        exit_action.setToolTip("Close the application (Ctrl+Q)\n"
                              "Running operations will be stopped safely")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Tools Menu
        tools_menu = menubar.addMenu("&Tools")
        tools_menu.setToolTip("Utility functions and maintenance tools")
        
        # Refresh Symbols Action
        refresh_symbols_action = QAction("&Refresh All Symbols", self)
        refresh_symbols_action.setStatusTip("Refresh symbols from all exchanges")
        refresh_symbols_action.setToolTip("Force refresh all trading symbols from Bybit and Binance\n"
                                         "This will clear cached symbols and fetch the latest available pairs\n"
                                         "Useful when new trading pairs are added to exchanges")
        refresh_symbols_action.triggered.connect(self._refresh_all_symbols)
        tools_menu.addAction(refresh_symbols_action)
        
        # Test Connections Action
        test_connections_action = QAction("&Test API Connections", self)
        test_connections_action.setStatusTip("Test connections to all exchanges")
        test_connections_action.setToolTip("Test connectivity to all exchange APIs\n"
                                          "Verifies that Bybit and Binance are accessible\n"
                                          "Helps diagnose network or API issues")
        test_connections_action.triggered.connect(self._test_all_connections)
        tools_menu.addAction(test_connections_action)
        
        tools_menu.addSeparator()
        
        # Clear Logs Action
        clear_logs_action = QAction("&Clear Logs", self)
        clear_logs_action.setStatusTip("Clear application logs")
        clear_logs_action.setToolTip("Clear all log messages from the Logs & Progress tab\n"
                                    "Note: This only clears the display, log files are preserved")
        clear_logs_action.triggered.connect(self._clear_logs)
        tools_menu.addAction(clear_logs_action)
        
        # Help Menu
        help_menu = menubar.addMenu("&Help")
        help_menu.setToolTip("Documentation, support, and application information")
        
        # Documentation Action
        docs_action = QAction("&Documentation", self)
        docs_action.setStatusTip("Open online documentation and user guide")
        docs_action.setToolTip("Open the comprehensive documentation including:\n"
                              "• Installation and setup instructions\n"
                              "• Usage examples and tutorials\n"
                              "• Troubleshooting guide\n"
                              "• API reference and configuration options")
        docs_action.triggered.connect(self._open_documentation)
        help_menu.addAction(docs_action)
        
        help_menu.addSeparator()
        
        # About Action
        about_action = QAction("&About", self)
        about_action.setStatusTip("About this application")
        about_action.setToolTip("View application information including:\n"
                               "• Version and build information\n"
                               "• License and copyright details\n"
                               "• Credits and acknowledgments\n"
                               "• Contact and support information")
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _setup_status_bar(self):
        """Setup status bar with progress indicators."""
        self.status_bar = QStatusBar()
        self.status_bar.setToolTip("Application status and progress information")
        self.setStatusBar(self.status_bar)
        
        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setToolTip("Current application status and operation progress\n"
                                    "Shows what the application is currently doing")
        self.status_bar.addWidget(self.status_label)
        
        # Progress bar (initially hidden)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setToolTip("Progress indicator for long-running operations\n"
                                    "Shows completion percentage for data fetching operations")
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        # Connection status
        self.connection_status = QLabel("Disconnected")
        self.connection_status.setStyleSheet("color: red; font-weight: bold;")
        self.connection_status.setToolTip("Exchange connection status indicator\n"
                                         "• Green: All exchanges connected\n"
                                         "• Yellow: Some exchanges connected\n"
                                         "• Red: No exchanges connected\n"
                                         "Click 'Test Connections' in Tools menu to refresh")
        self.status_bar.addPermanentWidget(self.connection_status)
    
    def _connect_signals(self):
        """Connect signals between components."""
        try:
            # API Manager signals
            self.api_manager.status_updated.connect(self._on_api_status_updated)
            self.api_manager.all_connections_failed.connect(self._on_all_connections_failed)
            
            # Symbol Manager signals
            self.symbol_manager.symbols_updated.connect(self._on_symbols_updated)
            self.symbol_manager.symbols_error.connect(self._on_symbols_error)
            
            # Data Fetcher signals
            self.data_fetcher.fetch_started.connect(self._on_fetch_started)
            self.data_fetcher.fetch_progress.connect(self._on_fetch_progress)
            self.data_fetcher.fetch_completed.connect(self._on_fetch_completed)
            self.data_fetcher.fetch_error.connect(self._on_fetch_error)
            
            self.logger.info("Signals connected successfully")
            
        except Exception as e:
            self.logger.error(f"Error connecting signals: {str(e)}")
    
    def _load_settings(self):
        """Load application settings."""
        try:
            settings = QSettings()
            
            # Window geometry
            geometry = settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
            
            # Window state
            state = settings.value("windowState")
            if state:
                self.restoreState(state)
            
            # Tab index
            tab_index = settings.value("currentTab", 0, type=int)
            self.tab_widget.setCurrentIndex(tab_index)
            
            self.logger.info("Settings loaded successfully")
            
        except Exception as e:
            self.logger.warning(f"Error loading settings: {str(e)}")
    
    def _save_settings(self):
        """Save application settings."""
        try:
            settings = QSettings()
            
            # Window geometry and state
            settings.setValue("geometry", self.saveGeometry())
            settings.setValue("windowState", self.saveState())
            
            # Current tab
            settings.setValue("currentTab", self.tab_widget.currentIndex())
            
            self.logger.info("Settings saved successfully")
            
        except Exception as e:
            self.logger.warning(f"Error saving settings: {str(e)}")
    
    def _auto_connect(self):
        """Auto-connect to APIs on startup."""
        try:
            self.status_label.setText("Connecting to APIs...")
            self.api_manager.test_all_connections()
            
        except Exception as e:
            self.logger.error(f"Error during auto-connect: {str(e)}")
    
    def _on_api_status_updated(self, exchange: str, status_info: Dict[str, Any]):
        """Handle API status updates."""
        # Update connection status in status bar
        connected_count = sum(1 for client in self.api_manager.clients.values() 
                            if client.status.value == "Connected")
        total_count = len(self.api_manager.clients)
        
        if connected_count > 0:
            self.connection_status.setText(f"Connected ({connected_count}/{total_count})")
            self.connection_status.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.connection_status.setText("Disconnected")
            self.connection_status.setStyleSheet("color: red; font-weight: bold;")
    
    def _on_all_connections_failed(self, error_messages: List[str]):
        """Handle all connections failed event."""
        self.connection_status.setText("All Failed")
        self.connection_status.setStyleSheet("color: red; font-weight: bold;")
        
        # Show error dialog
        error_msg = "Failed to connect to all exchanges:\n\n" + "\n".join(error_messages)
        self._show_error("Connection Error", error_msg)
    
    def _on_symbols_updated(self, exchange: str, symbol_type: str, count: int):
        """Handle symbols updated event."""
        self.status_label.setText(f"Updated {count} {symbol_type} symbols for {exchange}")
    
    def _on_symbols_error(self, exchange: str, symbol_type: str, error_message: str):
        """Handle symbols error event."""
        self.status_label.setText(f"Error fetching {symbol_type} symbols from {exchange}")
        self.logger.error(f"Symbol error - {exchange} {symbol_type}: {error_message}")
    
    def _on_fetch_started(self, total_symbols: int):
        """Handle fetch started event."""
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(total_symbols)
        self.progress_bar.setValue(0)
        self.status_label.setText(f"Fetching data for {total_symbols} symbols...")
    
    def _on_fetch_progress(self, current: int, total: int, message: str):
        """Handle fetch progress updates."""
        self.progress_bar.setValue(current)
        self.status_label.setText(message)
    
    def _on_fetch_completed(self, success_count: int, total_count: int):
        """Handle fetch completed event."""
        self.progress_bar.setVisible(False)
        self.status_label.setText(f"Fetch completed: {success_count}/{total_count} successful")
        
        # Show completion message
        if success_count == total_count:
            QMessageBox.information(self, "Fetch Complete", 
                                  f"Successfully fetched data for all {total_count} symbols!")
        else:
            failed_count = total_count - success_count
            QMessageBox.warning(self, "Fetch Complete", 
                              f"Fetch completed with {failed_count} failures.\n"
                              f"Successfully fetched: {success_count}/{total_count}")
    
    def _on_fetch_error(self, symbol: str, error_message: str):
        """Handle fetch error event."""
        self.logger.error(f"Fetch error for {symbol}: {error_message}")
    
    def _export_config(self):
        """Export current configuration."""
        try:
            from PySide6.QtWidgets import QFileDialog
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Export Configuration", "config.json", 
                "JSON Files (*.json);;All Files (*)"
            )
            
            if file_path:
                if self.config_manager.export_config(file_path):
                    self.status_label.setText(f"Configuration exported to {file_path}")
                    QMessageBox.information(self, "Export Successful", 
                                          f"Configuration exported to {file_path}")
                else:
                    self._show_error("Export Failed", "Failed to export configuration")
        except Exception as e:
            self._show_error("Export Error", f"Error exporting configuration:\n{str(e)}")
    
    def _import_config(self):
        """Import configuration from file."""
        try:
            from PySide6.QtWidgets import QFileDialog
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Import Configuration", "", 
                "JSON Files (*.json);;All Files (*)"
            )
            
            if file_path:
                if self.config_manager.import_config(file_path):
                    self.status_label.setText(f"Configuration imported from {file_path}")
                    QMessageBox.information(self, "Import Successful", 
                                          f"Configuration imported from {file_path}")
                else:
                    self._show_error("Import Failed", "Failed to import configuration")
        except Exception as e:
            self._show_error("Import Error", f"Error importing configuration:\n{str(e)}")
    
    def _refresh_all_symbols(self):
        """Refresh symbols from all exchanges."""
        try:
            self.status_label.setText("Refreshing all symbols...")
            self.symbol_manager.refresh_all_symbols(force_refresh=True)
        except Exception as e:
            self._show_error("Refresh Error", f"Error refreshing symbols:\n{str(e)}")
    
    def _test_all_connections(self):
        """Test connections to all exchanges."""
        try:
            self.status_label.setText("Testing connections...")
            self.api_manager.test_all_connections()
        except Exception as e:
            self._show_error("Connection Test Error", f"Error testing connections:\n{str(e)}")
    
    def _clear_logs(self):
        """Clear application logs."""
        try:
            self.logs_tab.clear_logs()
            self.status_label.setText("Logs cleared")
        except Exception as e:
            self._show_error("Clear Logs Error", f"Error clearing logs:\n{str(e)}")
    
    def _open_documentation(self):
        """Open documentation."""
        # This would open documentation URL or local files
        QMessageBox.information(self, "Documentation", 
                              "Documentation will be available at:\nhttps://github.com/your-repo/crypto-data-management")
    
    def _show_about(self):
        """Show about dialog."""
        dialog = AboutDialog(self)
        dialog.exec()
    
    def _show_error(self, title: str, message: str, details: str = None):
        """Show error dialog."""
        ErrorDialog.show_error(title, message, self, details)
    
    def _show_warning(self, title: str, message: str, details: str = None):
        """Show warning dialog."""
        ErrorDialog.show_warning(title, message, self, details)
    
    def _show_critical_error(self, title: str, message: str, details: str = None):
        """Show critical error dialog and optionally exit."""
        ErrorDialog.show_critical_error(title, message, self, details)
    
    def closeEvent(self, event):
        """Handle application close event."""
        try:
            # Save settings
            self._save_settings()
            
            # Stop any running operations
            if self.data_fetcher.is_fetching():
                reply = QMessageBox.question(self, "Confirm Exit", 
                                           "Data fetching is in progress. Are you sure you want to exit?",
                                           QMessageBox.Yes | QMessageBox.No,
                                           QMessageBox.No)
                
                if reply == QMessageBox.Yes:
                    self.data_fetcher.stop_fetch()
                else:
                    event.ignore()
                    return
            
            # Stop symbol manager auto-refresh
            self.symbol_manager.stop_auto_refresh()
            
            self.logger.info("Application closing")
            event.accept()
            
        except Exception as e:
            self.logger.error(f"Error during application close: {str(e)}")
            event.accept()  # Close anyway