"""
Logs tab for displaying application logs and progress information.
"""

import logging
import os
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QComboBox, QCheckBox, QGroupBox, QSplitter,
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont


class LogsTab(QWidget):
    """Tab for displaying application logs and progress."""
    
    def __init__(self):
        """Initialize logs tab."""
        super().__init__()
        
        self.logger = logging.getLogger("logs_tab")
        
        self._setup_ui()
        self._setup_logging_handler()
        
        # Auto-refresh timer for log files
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self._refresh_logs)
        self.refresh_timer.start(10000)  # Refresh every 10 seconds
    
    def _setup_ui(self):
        """Setup user interface."""
        layout = QVBoxLayout(self)
        
        # Title
        title_label = QLabel("Application Logs & Progress")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title_label)
        
        # Control panel
        control_group = QGroupBox("Log Control")
        control_layout = QHBoxLayout(control_group)
        
        # Log level filter
        control_layout.addWidget(QLabel("Level:"))
        self.level_combo = QComboBox()
        self.level_combo.addItems(["All", "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        self.level_combo.setCurrentText("INFO")
        self.level_combo.setToolTip("Filter logs by level")
        self.level_combo.currentTextChanged.connect(self._filter_logs)
        control_layout.addWidget(self.level_combo)
        
        # Auto-scroll checkbox
        self.auto_scroll_checkbox = QCheckBox("Auto-scroll")
        self.auto_scroll_checkbox.setChecked(True)
        self.auto_scroll_checkbox.setToolTip("Automatically scroll to newest log entries")
        control_layout.addWidget(self.auto_scroll_checkbox)
        
        control_layout.addStretch()
        
        # Clear logs button
        clear_button = QPushButton("🗑️ Clear Display")
        clear_button.setToolTip("Clear log display (does not delete log files)")
        clear_button.clicked.connect(self.clear_logs)
        control_layout.addWidget(clear_button)
        
        # Export logs button
        export_button = QPushButton("💾 Export Logs")
        export_button.setToolTip("Export logs to file")
        export_button.clicked.connect(self._export_logs)
        control_layout.addWidget(export_button)
        
        # Refresh button
        refresh_button = QPushButton("🔄 Refresh")
        refresh_button.setToolTip("Refresh log display")
        refresh_button.clicked.connect(self._refresh_logs)
        control_layout.addWidget(refresh_button)
        
        layout.addWidget(control_group)
        
        # Main log display
        splitter = QSplitter(Qt.Vertical)
        layout.addWidget(splitter)
        
        # Real-time logs
        realtime_group = QGroupBox("Real-time Application Logs")
        realtime_layout = QVBoxLayout(realtime_group)
        
        self.realtime_log = QTextEdit()
        self.realtime_log.setMaximumHeight(300)
        self.realtime_log.setFont(QFont("Consolas", 9))
        self.realtime_log.setToolTip("Real-time application log messages")
        realtime_layout.addWidget(self.realtime_log)
        
        splitter.addWidget(realtime_group)
        
        # File logs
        file_group = QGroupBox("Log Files")
        file_layout = QVBoxLayout(file_group)
        
        # File selection
        file_control_layout = QHBoxLayout()
        file_control_layout.addWidget(QLabel("Log File:"))
        
        self.file_combo = QComboBox()
        self.file_combo.setToolTip("Select log file to display")
        self.file_combo.currentTextChanged.connect(self._load_log_file)
        file_control_layout.addWidget(self.file_combo)
        
        file_control_layout.addStretch()
        
        # File info
        self.file_info_label = QLabel("No file selected")
        file_control_layout.addWidget(self.file_info_label)
        
        file_layout.addLayout(file_control_layout)
        
        # File log display
        self.file_log = QTextEdit()
        self.file_log.setFont(QFont("Consolas", 9))
        self.file_log.setToolTip("Contents of selected log file")
        file_layout.addWidget(self.file_log)
        
        splitter.addWidget(file_group)
        
        # Set splitter proportions
        splitter.setSizes([200, 400])
        
        # Status label
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        # Load log files
        self._load_log_files()
    
    def _setup_logging_handler(self):
        """Setup custom logging handler to capture logs."""
        # This would be implemented to capture logs in real-time
        # For now, we'll just add some sample logs
        self._add_log_entry("INFO", "Logs tab initialized")
    
    def _load_log_files(self):
        """Load available log files."""
        try:
            logs_dir = os.path.join(os.getcwd(), "logs") 
            
            if not os.path.exists(logs_dir):
                os.makedirs(logs_dir, exist_ok=True)
                # Temporarily disconnect signal to avoid triggering _load_log_file with empty string
                self.file_combo.currentTextChanged.disconnect()
                self.file_combo.clear()
                self.file_combo.addItem("No log files found")
                self.file_combo.currentTextChanged.connect(self._load_log_file)
                return
            
            log_files = [f for f in os.listdir(logs_dir) if f.endswith('.log')]
            log_files.sort(reverse=True)  # Newest first
            
            # Temporarily disconnect signal to avoid triggering _load_log_file with empty string
            self.file_combo.currentTextChanged.disconnect()
            self.file_combo.clear()
            if log_files:
                self.file_combo.addItems(log_files)
                self._update_status(f"Found {len(log_files)} log files")
            else:
                self.file_combo.addItem("No log files found")
                self._update_status("No log files found")
            # Reconnect signal
            self.file_combo.currentTextChanged.connect(self._load_log_file)
                
        except Exception as e:
            self.logger.error(f"Error loading log files: {str(e)}")
            self._update_status(f"Error loading log files: {str(e)}")
    
    def _load_log_file(self, filename: str):
        """Load and display selected log file."""
        try:
            # Skip if filename is empty or None
            if not filename or filename == "No log files found":
                self.file_log.clear()
                self.file_info_label.setText("No file selected")
                return
            
            logs_dir = os.path.join(os.getcwd(), "logs")
            file_path = os.path.join(logs_dir, filename)
            
            if not os.path.exists(file_path):
                self.file_log.setText("File not found")
                self.file_info_label.setText("File not found")
                return
            
            # Get file info
            file_size = os.path.getsize(file_path)
            file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            
            # Read file content (limit to last 10MB for performance)
            max_size = 10 * 1024 * 1024  # 10MB
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                if file_size > max_size:
                    f.seek(file_size - max_size)
                    content = f.read()
                    content = "... (file truncated to show last 10MB) ...\n\n" + content
                else:
                    content = f.read()
            
            self.file_log.setText(content)
            
            # Update file info
            size_mb = file_size / (1024 * 1024)
            self.file_info_label.setText(f"{size_mb:.1f}MB, modified {file_mtime.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Auto-scroll to bottom
            if self.auto_scroll_checkbox.isChecked():
                scrollbar = self.file_log.verticalScrollBar()
                scrollbar.setValue(scrollbar.maximum())
            
        except Exception as e:
            self.logger.error(f"Error loading log file {filename}: {str(e)}")
            self.file_log.setText(f"Error loading file: {str(e)}")
            self.file_info_label.setText("Error loading file")
    
    def _filter_logs(self):
        """Filter logs by selected level."""
        # This would be implemented to filter displayed logs
        level = self.level_combo.currentText()
        self._update_status(f"Filter set to: {level}")
    
    def _refresh_logs(self):
        """Refresh logs display."""
        # Reload log files list
        current_file = self.file_combo.currentText()
        self._load_log_files()
        
        # Reload current file if it still exists
        if current_file in [self.file_combo.itemText(i) for i in range(self.file_combo.count())]:
            self.file_combo.setCurrentText(current_file)
            self._load_log_file(current_file)
    
    def _export_logs(self):
        """Export logs to file."""
        try:
            # Get export path
            filename, _ = QFileDialog.getSaveFileName(
                self, 
                "Export Logs",
                f"crypto_data_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                "Text Files (*.txt);;All Files (*)"
            )
            
            if not filename:
                return
            
            # Export content
            content = ""
            
            # Add real-time logs
            content += "=== REAL-TIME LOGS ===\n"
            content += self.realtime_log.toPlainText()
            content += "\n\n"
            
            # Add file logs
            if self.file_combo.currentText() != "No log files found":
                content += f"=== FILE LOG: {self.file_combo.currentText()} ===\n"
                content += self.file_log.toPlainText()
            
            # Write to file
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            
            QMessageBox.information(self, "Export Complete", f"Logs exported to:\n{filename}")
            self._update_status(f"Logs exported to {filename}")
            
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Error exporting logs:\n{str(e)}")
            self._update_status(f"Export error: {str(e)}")
    
    def _add_log_entry(self, level: str, message: str):
        """Add log entry to real-time display."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}"
        
        self.realtime_log.append(log_entry)
        
        # Auto-scroll if enabled
        if self.auto_scroll_checkbox.isChecked():
            scrollbar = self.realtime_log.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
    
    def _update_status(self, message: str):
        """Update status label."""
        self.status_label.setText(message)
    
    def clear_logs(self):
        """Clear log displays."""
        self.realtime_log.clear()
        self._update_status("Log display cleared")
    
    def add_log(self, level: str, message: str):
        """Add log message (called from other components)."""
        self._add_log_entry(level, message)
    
    def get_log_summary(self) -> dict:
        """Get summary of log information."""
        logs_dir = os.path.join(os.getcwd(), "logs")
        
        if not os.path.exists(logs_dir):
            return {
                'log_files_count': 0,
                'total_size_mb': 0,
                'latest_file': None
            }
        
        try:
            log_files = [f for f in os.listdir(logs_dir) if f.endswith('.log')]
            total_size = sum(os.path.getsize(os.path.join(logs_dir, f)) for f in log_files)
            
            latest_file = None
            if log_files:
                latest_file = max(log_files, key=lambda f: os.path.getmtime(os.path.join(logs_dir, f)))
            
            return {
                'log_files_count': len(log_files),
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'latest_file': latest_file
            }
            
        except Exception as e:
            self.logger.error(f"Error getting log summary: {str(e)}")
            return {
                'log_files_count': 0,
                'total_size_mb': 0,
                'latest_file': None
            }