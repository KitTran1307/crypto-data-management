"""
Configuration dialog for managing application settings.
"""

import json
from typing import Dict, Any

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox,
    QGroupBox, QFormLayout, QDialogButtonBox, QTabWidget,
    QWidget, QMessageBox, QFileDialog
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


class ConfigDialog(QDialog):
    """Configuration dialog for application settings."""
    
    # Signal emitted when configuration is updated
    config_updated = Signal(dict)
    
    def __init__(self, config_manager, parent=None):
        """
        Initialize configuration dialog.
        
        Args:
            config_manager: ConfigManager instance
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.config_manager = config_manager
        self.current_config = config_manager.get_all()
        
        self.setWindowTitle("Configuration - Crypto Data Management")
        self.setModal(True)
        self.setMinimumSize(600, 500)
        self.resize(700, 600)
        
        # Set window icon (if available)
        try:
            self.setWindowIcon(QIcon("assets/icon.ico"))
        except:
            pass
        
        self._setup_ui()
        self._load_current_config()
        self._apply_styling()
    
    def _setup_ui(self):
        """Setup user interface."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title_label = QLabel("Application Configuration")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #007bff; margin-bottom: 10px;")
        layout.addWidget(title_label)
        
        # Tab widget for different configuration sections
        self.tab_widget = QTabWidget()
        self.tab_widget.setToolTip("Configuration sections - click tabs to switch between different settings")
        layout.addWidget(self.tab_widget)
        
        # Create tabs
        self._create_api_tab()
        self._create_data_tab()
        self._create_storage_tab()
        self._create_ui_tab()
        
        # Button section
        self._create_buttons(layout)
    
    def _create_api_tab(self):
        """Create API configuration tab."""
        api_widget = QWidget()
        api_layout = QVBoxLayout(api_widget)
        
        # API Connection Settings
        conn_group = QGroupBox("Connection Settings")
        conn_layout = QFormLayout(conn_group)
        
        # Timeout
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(5, 300)
        self.timeout_spin.setSuffix(" seconds")
        self.timeout_spin.setToolTip("Request timeout in seconds\\nRecommended: 30 seconds")
        conn_layout.addRow("Request Timeout:", self.timeout_spin)
        
        # Retry attempts
        self.retry_spin = QSpinBox()
        self.retry_spin.setRange(1, 10)
        self.retry_spin.setToolTip("Number of retry attempts for failed requests\\nRecommended: 3 attempts")
        conn_layout.addRow("Retry Attempts:", self.retry_spin)
        
        api_layout.addWidget(conn_group)
        
        # API Priority Settings
        priority_group = QGroupBox("Exchange Priority Order")
        priority_layout = QVBoxLayout(priority_group)
        
        priority_label = QLabel("Drag to reorder exchange priority (higher = preferred):")
        priority_label.setStyleSheet("color: #6c757d; margin-bottom: 10px;")
        priority_layout.addWidget(priority_label)
        
        # Priority controls (simplified for now)
        self.priority_layout = QVBoxLayout()
        
        self.bybit_check = QCheckBox("Bybit (Derivatives & Spot)")
        self.bybit_check.setToolTip("Enable Bybit exchange API\\nSupports both spot and futures markets")
        self.priority_layout.addWidget(self.bybit_check)
        
        self.binance_check = QCheckBox("Binance (Spot & Futures)")
        self.binance_check.setToolTip("Enable Binance exchange API\\nLargest cryptocurrency exchange")
        self.priority_layout.addWidget(self.binance_check)
        
        priority_layout.addLayout(self.priority_layout)
        api_layout.addWidget(priority_group)
        
        api_layout.addStretch()
        self.tab_widget.addTab(api_widget, "🔗 API Settings")
    
    def _create_data_tab(self):
        """Create data fetching configuration tab."""
        data_widget = QWidget()
        data_layout = QVBoxLayout(data_widget)
        
        # Default Data Settings
        defaults_group = QGroupBox("Default Data Fetching Settings")
        defaults_layout = QFormLayout(defaults_group)
        
        # Default interval
        self.interval_combo = QComboBox()
        self.interval_combo.addItems(["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"])
        self.interval_combo.setToolTip("Default timeframe for OHLC data\\n"
                                      "1m = 1 minute, 1h = 1 hour, 1d = 1 day, etc.")
        defaults_layout.addRow("Default Interval:", self.interval_combo)
        
        # Default period
        self.period_spin = QSpinBox()
        self.period_spin.setRange(1, 3650)  # 1 day to 10 years
        self.period_spin.setSuffix(" days")
        self.period_spin.setToolTip("Default number of days to fetch\\n"
                                   "Larger periods take longer to download")
        defaults_layout.addRow("Default Period:", self.period_spin)
        
        # Default storage format
        self.storage_combo = QComboBox()
        self.storage_combo.addItems(["sqlite", "csv", "xlsm"])
        self.storage_combo.setToolTip("Default storage format for downloaded data\\n"
                                     "SQLite: Fast database queries\\n"
                                     "CSV: Universal compatibility\\n"
                                     "XLSM: Excel with multiple worksheets")
        defaults_layout.addRow("Default Storage:", self.storage_combo)
        
        data_layout.addWidget(defaults_group)
        
        # Performance Settings
        perf_group = QGroupBox("Performance Settings")
        perf_layout = QFormLayout(perf_group)
        
        # Max concurrent requests
        self.concurrent_spin = QSpinBox()
        self.concurrent_spin.setRange(1, 10)
        self.concurrent_spin.setToolTip("Maximum concurrent API requests\\n"
                                       "Higher values = faster but may hit rate limits")
        perf_layout.addRow("Max Concurrent Requests:", self.concurrent_spin)
        
        # Batch size
        self.batch_spin = QSpinBox()
        self.batch_spin.setRange(100, 5000)
        self.batch_spin.setToolTip("Number of data points per API request\\n"
                                  "Larger batches = fewer requests but more memory")
        perf_layout.addRow("Batch Size:", self.batch_spin)
        
        data_layout.addWidget(perf_group)
        
        data_layout.addStretch()
        self.tab_widget.addTab(data_widget, "📊 Data Settings")
    
    def _create_storage_tab(self):
        """Create storage configuration tab."""
        storage_widget = QWidget()
        storage_layout = QVBoxLayout(storage_widget)
        
        # Storage Paths
        paths_group = QGroupBox("Storage Locations")
        paths_layout = QFormLayout(paths_group)
        
        # Data directory
        data_dir_layout = QHBoxLayout()
        self.data_dir_edit = QLineEdit()
        self.data_dir_edit.setToolTip("Directory where data files are stored\\n"
                                     "Use absolute path or relative to application")
        data_dir_layout.addWidget(self.data_dir_edit)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_data_directory)
        browse_btn.setToolTip("Browse for data directory")
        data_dir_layout.addWidget(browse_btn)
        
        paths_layout.addRow("Data Directory:", data_dir_layout)
        
        # Log directory
        log_dir_layout = QHBoxLayout()
        self.log_dir_edit = QLineEdit()
        self.log_dir_edit.setToolTip("Directory where log files are stored")
        log_dir_layout.addWidget(self.log_dir_edit)
        
        browse_log_btn = QPushButton("Browse...")
        browse_log_btn.clicked.connect(self._browse_log_directory)
        browse_log_btn.setToolTip("Browse for log directory")
        log_dir_layout.addWidget(browse_log_btn)
        
        paths_layout.addRow("Log Directory:", log_dir_layout)
        
        storage_layout.addWidget(paths_group)
        
        # Compression Settings
        compression_group = QGroupBox("Compression Settings")
        compression_layout = QFormLayout(compression_group)
        
        # Enable CSV compression
        self.compress_csv_check = QCheckBox("Enable CSV compression")
        self.compress_csv_check.setToolTip("Compress CSV files using gzip\\n"
                                          "Saves disk space but slightly slower access")
        compression_layout.addRow("", self.compress_csv_check)
        
        # Compression threshold
        self.compression_threshold_spin = QDoubleSpinBox()
        self.compression_threshold_spin.setRange(0.1, 100.0)
        self.compression_threshold_spin.setSingleStep(0.1)
        self.compression_threshold_spin.setSuffix(" MB")
        self.compression_threshold_spin.setToolTip("Compress files larger than this size\\n"
                                                  "Smaller files remain uncompressed for speed")
        compression_layout.addRow("Compression Threshold:", self.compression_threshold_spin)
        
        storage_layout.addWidget(compression_group)
        
        # Database Settings
        db_group = QGroupBox("Database Settings")
        db_layout = QFormLayout(db_group)
        
        # Auto-vacuum
        self.auto_vacuum_check = QCheckBox("Enable auto-vacuum")
        self.auto_vacuum_check.setToolTip("Automatically optimize database size\\n"
                                         "Reduces file size but may impact performance")
        db_layout.addRow("", self.auto_vacuum_check)
        
        # WAL mode
        self.wal_mode_check = QCheckBox("Enable WAL mode")
        self.wal_mode_check.setToolTip("Write-Ahead Logging for better concurrency\\n"
                                      "Recommended for better performance")
        db_layout.addRow("", self.wal_mode_check)
        
        storage_layout.addWidget(db_group)
        
        storage_layout.addStretch()
        self.tab_widget.addTab(storage_widget, "💾 Storage Settings")
    
    def _create_ui_tab(self):
        """Create UI configuration tab."""
        ui_widget = QWidget()
        ui_layout = QVBoxLayout(ui_widget)
        
        # Interface Settings
        interface_group = QGroupBox("Interface Settings")
        interface_layout = QFormLayout(interface_group)
        
        # Theme
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Light", "Dark", "Auto"])
        self.theme_combo.setToolTip("Application color theme\\n"
                                   "Auto: Follow system theme")
        interface_layout.addRow("Theme:", self.theme_combo)
        
        # Font size
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 20)
        self.font_size_spin.setSuffix(" pt")
        self.font_size_spin.setToolTip("Base font size for the application")
        interface_layout.addRow("Font Size:", self.font_size_spin)
        
        # Auto-refresh interval
        self.refresh_spin = QSpinBox()
        self.refresh_spin.setRange(60, 3600)  # 1 minute to 1 hour
        self.refresh_spin.setSuffix(" seconds")
        self.refresh_spin.setToolTip("Automatic symbol refresh interval\\n"
                                    "0 = disable auto-refresh")
        interface_layout.addRow("Auto-refresh Symbols:", self.refresh_spin)
        
        ui_layout.addWidget(interface_group)
        
        # Notification Settings
        notif_group = QGroupBox("Notifications")
        notif_layout = QFormLayout(notif_group)
        
        # Show notifications
        self.notifications_check = QCheckBox("Enable desktop notifications")
        self.notifications_check.setToolTip("Show system notifications for completed operations")
        notif_layout.addRow("", self.notifications_check)
        
        # Sound notifications
        self.sound_check = QCheckBox("Enable sound notifications")
        self.sound_check.setToolTip("Play sound when operations complete")
        notif_layout.addRow("", self.sound_check)
        
        ui_layout.addWidget(notif_group)
        
        ui_layout.addStretch()
        self.tab_widget.addTab(ui_widget, "🖥️ Interface Settings")
    
    def _create_buttons(self, layout):
        """Create dialog buttons."""
        button_layout = QHBoxLayout()
        
        # Import/Export buttons
        import_btn = QPushButton("📥 Import Config")
        import_btn.clicked.connect(self._import_config)
        import_btn.setToolTip("Import configuration from JSON file")
        button_layout.addWidget(import_btn)
        
        export_btn = QPushButton("📤 Export Config")
        export_btn.clicked.connect(self._export_config)
        export_btn.setToolTip("Export current configuration to JSON file")
        button_layout.addWidget(export_btn)
        
        # Reset button
        reset_btn = QPushButton("🔄 Reset to Defaults")
        reset_btn.clicked.connect(self._reset_to_defaults)
        reset_btn.setToolTip("Reset all settings to default values")
        button_layout.addWidget(reset_btn)
        
        button_layout.addStretch()
        
        # Standard buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply
        )
        button_box.button(QDialogButtonBox.Ok).setToolTip("Save changes and close dialog")
        button_box.button(QDialogButtonBox.Cancel).setToolTip("Discard changes and close dialog")
        button_box.button(QDialogButtonBox.Apply).setToolTip("Apply changes without closing dialog")
        
        button_box.accepted.connect(self._save_and_close)
        button_box.rejected.connect(self.reject)
        button_box.button(QDialogButtonBox.Apply).clicked.connect(self._apply_changes)
        button_layout.addWidget(button_box)
        
        layout.addLayout(button_layout)
    
    def _load_current_config(self):
        """Load current configuration into UI controls."""
        # API settings
        api_config = self.current_config.get("api", {})
        self.timeout_spin.setValue(api_config.get("timeout_seconds", 30))
        self.retry_spin.setValue(api_config.get("retry_attempts", 3))
        
        # Exchange priorities
        priority_order = api_config.get("priority_order", ["Bybit", "Binance"])
        self.bybit_check.setChecked("Bybit" in priority_order)
        self.binance_check.setChecked("Binance" in priority_order)
        
        # Data settings
        data_config = self.current_config.get("data_fetching", {})
        interval = data_config.get("default_interval", "1h")
        if interval in ["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"]:
            self.interval_combo.setCurrentText(interval)
        
        self.period_spin.setValue(data_config.get("default_period_days", 365))
        
        storage_format = data_config.get("default_storage_format", "sqlite")
        if storage_format in ["sqlite", "csv", "xlsm"]:
            self.storage_combo.setCurrentText(storage_format)
        
        # Performance settings (with defaults)
        self.concurrent_spin.setValue(data_config.get("max_concurrent_requests", 3))
        self.batch_spin.setValue(data_config.get("batch_size", 1000))
        
        # Storage settings
        storage_config = self.current_config.get("storage", {})
        self.data_dir_edit.setText(storage_config.get("data_directory", "data"))
        self.log_dir_edit.setText(storage_config.get("log_directory", "logs"))
        self.compress_csv_check.setChecked(storage_config.get("compress_csv", True))
        self.compression_threshold_spin.setValue(storage_config.get("compression_threshold_mb", 1.0))
        self.auto_vacuum_check.setChecked(storage_config.get("auto_vacuum", False))
        self.wal_mode_check.setChecked(storage_config.get("wal_mode", True))
        
        # UI settings
        ui_config = self.current_config.get("ui", {})
        theme = ui_config.get("theme", "Light")
        if theme in ["Light", "Dark", "Auto"]:
            self.theme_combo.setCurrentText(theme)
        
        self.font_size_spin.setValue(ui_config.get("font_size", 10))
        self.refresh_spin.setValue(ui_config.get("auto_refresh_interval", 3600))
        self.notifications_check.setChecked(ui_config.get("enable_notifications", True))
        self.sound_check.setChecked(ui_config.get("enable_sounds", False))
    
    def _get_config_from_ui(self) -> Dict[str, Any]:
        """Get configuration dictionary from UI controls."""
        # Build priority order
        priority_order = []
        if self.bybit_check.isChecked():
            priority_order.append("Bybit")
        if self.binance_check.isChecked():
            priority_order.append("Binance")
        
        return {
            "api": {
                "timeout_seconds": self.timeout_spin.value(),
                "retry_attempts": self.retry_spin.value(),
                "priority_order": priority_order
            },
            "data_fetching": {
                "default_interval": self.interval_combo.currentText(),
                "default_period_days": self.period_spin.value(),
                "default_storage_format": self.storage_combo.currentText(),
                "max_concurrent_requests": self.concurrent_spin.value(),
                "batch_size": self.batch_spin.value()
            },
            "storage": {
                "data_directory": self.data_dir_edit.text(),
                "log_directory": self.log_dir_edit.text(),
                "compress_csv": self.compress_csv_check.isChecked(),
                "compression_threshold_mb": self.compression_threshold_spin.value(),
                "auto_vacuum": self.auto_vacuum_check.isChecked(),
                "wal_mode": self.wal_mode_check.isChecked()
            },
            "ui": {
                "theme": self.theme_combo.currentText(),
                "font_size": self.font_size_spin.value(),
                "auto_refresh_interval": self.refresh_spin.value(),
                "enable_notifications": self.notifications_check.isChecked(),
                "enable_sounds": self.sound_check.isChecked()
            }
        }
    
    def _browse_data_directory(self):
        """Browse for data directory."""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Data Directory", self.data_dir_edit.text()
        )
        if directory:
            self.data_dir_edit.setText(directory)
    
    def _browse_log_directory(self):
        """Browse for log directory."""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Log Directory", self.log_dir_edit.text()
        )
        if directory:
            self.log_dir_edit.setText(directory)
    
    def _import_config(self):
        """Import configuration from file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Configuration", "", "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    imported_config = json.load(f)
                
                # Update current config
                self.current_config.update(imported_config)
                
                # Reload UI
                self._load_current_config()
                
                QMessageBox.information(
                    self, "Import Successful", 
                    f"Configuration imported from {file_path}"
                )
                
            except Exception as e:
                QMessageBox.critical(
                    self, "Import Failed", 
                    f"Failed to import configuration:\\n{str(e)}"
                )
    
    def _export_config(self):
        """Export configuration to file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Configuration", "config.json", 
            "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                config = self._get_config_from_ui()
                
                with open(file_path, 'w') as f:
                    json.dump(config, f, indent=2)
                
                QMessageBox.information(
                    self, "Export Successful", 
                    f"Configuration exported to {file_path}"
                )
                
            except Exception as e:
                QMessageBox.critical(
                    self, "Export Failed", 
                    f"Failed to export configuration:\\n{str(e)}"
                )
    
    def _reset_to_defaults(self):
        """Reset configuration to defaults."""
        reply = QMessageBox.question(
            self, "Reset to Defaults",
            "Are you sure you want to reset all settings to default values?\\n"
            "This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Get default config
            default_config = self.config_manager.get_default_config()
            self.current_config = default_config
            
            # Reload UI
            self._load_current_config()
            
            QMessageBox.information(
                self, "Reset Complete",
                "All settings have been reset to default values."
            )
    
    def _apply_changes(self):
        """Apply changes without closing dialog."""
        try:
            config = self._get_config_from_ui()
            
            # Update config manager
            for key, value in config.items():
                self.config_manager.set(key, value)
            
            # Save to file
            self.config_manager.save()
            
            # Emit signal
            self.config_updated.emit(config)
            
            # Update current config
            self.current_config = config
            
            QMessageBox.information(
                self, "Settings Applied",
                "Configuration has been applied successfully.\\n"
                "Some changes may require application restart to take effect."
            )
            
        except Exception as e:
            QMessageBox.critical(
                self, "Apply Failed",
                f"Failed to apply configuration:\\n{str(e)}"
            )
    
    def _save_and_close(self):
        """Save changes and close dialog."""
        self._apply_changes()
        self.accept()
    
    def _apply_styling(self):
        """Apply custom styling to dialog."""
        self.setStyleSheet("""
            QDialog {
                background-color: #f8f9fa;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #dee2e6;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #495057;
            }
            QTabWidget::pane {
                border: 1px solid #dee2e6;
                border-radius: 6px;
                background-color: white;
            }
            QTabWidget::tab-bar {
                alignment: center;
            }
            QTabBar::tab {
                background-color: #e9ecef;
                border: 1px solid #dee2e6;
                padding: 8px 16px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 1px solid white;
            }
            QTabBar::tab:hover {
                background-color: #f8f9fa;
            }
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QPushButton:pressed {
                background-color: #004085;
            }
            QCheckBox::indicator:checked {
                background-color: #007bff;
                border: 2px solid #007bff;
            }
            QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 6px 8px;
                background-color: white;
            }
            QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {
                border-color: #007bff;
                outline: none;
            }
        """)