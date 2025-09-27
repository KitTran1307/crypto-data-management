"""
Enhanced error dialog with detailed error information and user-friendly messaging.
Replaces console errors with professional dialog boxes.
"""

import sys
import traceback
from datetime import datetime
from typing import Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QTextEdit, QWidget, QScrollArea, QMessageBox, QApplication,
    QSizePolicy, QFrame, QDialogButtonBox
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QIcon, QPixmap


class ErrorDialog(QDialog):
    """Enhanced error dialog for user-friendly error handling."""
    
    def __init__(self, title: str, message: str, parent=None, details: str = None, 
                 error_type: str = "Error", suggest_restart: bool = False):
        """
        Initialize error dialog.
        
        Args:
            title: Dialog window title
            message: Main error message for user
            parent: Parent widget
            details: Technical details/stack trace
            error_type: Type of error (Error, Warning, Critical)
            suggest_restart: Whether to suggest application restart
        """
        super().__init__(parent)
        
        self.setWindowTitle(f"Crypto Data Management - {title}")
        self.setModal(True)
        self.setMinimumSize(500, 300)
        self.resize(600, 400)
        
        # Set window icon (if available)
        try:
            self.setWindowIcon(QIcon("assets/icon.ico"))
        except:
            pass
        
        self.error_type = error_type
        self.suggest_restart = suggest_restart
        
        self._setup_ui(title, message, details)
        self._apply_styling()
    
    def _setup_ui(self, title: str, message: str, details: Optional[str]):
        """Setup dialog UI."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header section
        header_frame = QFrame()
        header_frame.setFrameStyle(QFrame.StyledPanel)
        header_layout = QHBoxLayout(header_frame)
        
        # Error icon
        icon_label = QLabel()
        icon_label.setFixedSize(48, 48)
        icon_label.setAlignment(Qt.AlignCenter)
        
        # Set icon based on error type
        if self.error_type == "Critical":
            icon_label.setStyleSheet("background: #ff4444; border-radius: 24px; color: white; font-size: 24px; font-weight: bold;")
            icon_label.setText("✕")
            icon_label.setToolTip("Critical Error - May require application restart")
        elif self.error_type == "Warning":
            icon_label.setStyleSheet("background: #ffaa00; border-radius: 24px; color: white; font-size: 24px; font-weight: bold;")
            icon_label.setText("⚠")
            icon_label.setToolTip("Warning - Operation may continue")
        else:
            icon_label.setStyleSheet("background: #ff6666; border-radius: 24px; color: white; font-size: 24px; font-weight: bold;")
            icon_label.setText("!")
            icon_label.setToolTip("Error - Check details and try again")
        
        header_layout.addWidget(icon_label)
        
        # Title and message
        text_layout = QVBoxLayout()
        
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setWordWrap(True)
        text_layout.addWidget(title_label)
        
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setAlignment(Qt.AlignTop)
        message_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        text_layout.addWidget(message_label)
        
        header_layout.addLayout(text_layout, 1)
        layout.addWidget(header_frame)
        
        # Details section (if provided)
        if details:
            self._add_details_section(layout, details)
        
        # Suggestions section
        self._add_suggestions_section(layout)
        
        # Button section
        self._add_buttons(layout)
    
    def _add_details_section(self, layout: QVBoxLayout, details: str):
        """Add expandable details section."""
        # Details label
        details_label = QLabel("Technical Details:")
        details_font = QFont()
        details_font.setBold(True)
        details_label.setFont(details_font)
        layout.addWidget(details_label)
        
        # Details text area
        self.details_text = QTextEdit()
        self.details_text.setPlainText(details)
        self.details_text.setReadOnly(True)
        self.details_text.setMaximumHeight(150)
        self.details_text.setFont(QFont("Consolas", 9))
        self.details_text.setToolTip("Technical error details - useful for troubleshooting and bug reports")
        layout.addWidget(self.details_text)
        
        # Toggle details button
        self.toggle_details_btn = QPushButton("Hide Details")
        self.toggle_details_btn.clicked.connect(self._toggle_details)
        self.toggle_details_btn.setToolTip("Show or hide technical error details")
        layout.addWidget(self.toggle_details_btn)
    
    def _add_suggestions_section(self, layout: QVBoxLayout):
        """Add suggestions based on error type."""
        suggestions_label = QLabel("Suggested Actions:")
        suggestions_font = QFont()
        suggestions_font.setBold(True)
        suggestions_label.setFont(suggestions_font)
        layout.addWidget(suggestions_label)
        
        if self.error_type == "Critical":
            suggestions = [
                "• Restart the application",
                "• Check system resources (RAM, disk space)",
                "• Verify Python installation and dependencies",
                "• Report this error if it persists"
            ]
        elif self.error_type == "Warning":
            suggestions = [
                "• Operation may continue normally",
                "• Monitor application behavior",
                "• Check logs for additional information"
            ]
        else:
            suggestions = [
                "• Check your internet connection",
                "• Verify exchange API status",
                "• Try the operation again",
                "• Check application logs for more details"
            ]
        
        suggestions_text = QLabel("\\n".join(suggestions))
        suggestions_text.setWordWrap(True)
        suggestions_text.setStyleSheet("color: #666; margin-left: 10px;")
        suggestions_text.setToolTip("Recommended steps to resolve this issue")
        layout.addWidget(suggestions_text)
    
    def _add_buttons(self, layout: QVBoxLayout):
        """Add action buttons."""
        button_layout = QHBoxLayout()
        
        # Copy to clipboard button
        copy_btn = QPushButton("📋 Copy Error Details")
        copy_btn.clicked.connect(self._copy_to_clipboard)
        copy_btn.setToolTip("Copy error information to clipboard for support or debugging")
        button_layout.addWidget(copy_btn)
        
        # Restart suggestion button (for critical errors)
        if self.suggest_restart or self.error_type == "Critical":
            restart_btn = QPushButton("🔄 Restart Application")
            restart_btn.clicked.connect(self._restart_application)
            restart_btn.setToolTip("Close and restart the application")
            restart_btn.setStyleSheet("QPushButton { background-color: #ff6666; color: white; font-weight: bold; }")
            button_layout.addWidget(restart_btn)
        
        button_layout.addStretch()
        
        # OK button
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        ok_btn.setDefault(True)
        ok_btn.setToolTip("Close this dialog and continue")
        ok_btn.setMinimumWidth(80)
        button_layout.addWidget(ok_btn)
        
        layout.addLayout(button_layout)
    
    def _apply_styling(self):
        """Apply custom styling to dialog."""
        # Set overall dialog style based on error type
        if self.error_type == "Critical":
            border_color = "#ff4444"
        elif self.error_type == "Warning":
            border_color = "#ffaa00"
        else:
            border_color = "#ff6666"
        
        self.setStyleSheet(f"""
            QDialog {{
                background-color: #f8f9fa;
                border: 2px solid {border_color};
                border-radius: 8px;
            }}
            QFrame {{
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 6px;
                padding: 10px;
            }}
            QPushButton {{
                background-color: #007bff;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #0056b3;
            }}
            QPushButton:pressed {{
                background-color: #004085;
            }}
            QTextEdit {{
                background-color: #f8f9fa;
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 8px;
            }}
        """)
    
    def _toggle_details(self):
        """Toggle details visibility."""
        if self.details_text.isVisible():
            self.details_text.hide()
            self.toggle_details_btn.setText("Show Details")
            self.resize(self.width(), 300)
        else:
            self.details_text.show()
            self.toggle_details_btn.setText("Hide Details")
            self.resize(self.width(), 500)
    
    def _copy_to_clipboard(self):
        """Copy error details to clipboard."""
        try:
            clipboard = QApplication.clipboard()
            
            error_info = [
                f"Crypto Data Management System - Error Report",
                f"Timestamp: {datetime.now().isoformat()}",
                f"Error Type: {self.error_type}",
                f"Title: {self.windowTitle()}",
                "",
                "Technical Details:",
            ]
            
            if hasattr(self, 'details_text'):
                error_info.append(self.details_text.toPlainText())
            
            error_info.extend([
                "",
                "System Information:",
                f"Platform: {sys.platform}",
                f"Python Version: {sys.version}",
            ])
            
            clipboard.setText("\\n".join(error_info))
            
            # Show confirmation
            QMessageBox.information(self, "Copied", 
                                  "Error details copied to clipboard.\\n"
                                  "You can paste this information when reporting the issue.")
            
        except Exception as e:
            QMessageBox.warning(self, "Copy Failed", 
                              f"Failed to copy to clipboard: {str(e)}")
    
    def _restart_application(self):
        """Restart the application."""
        reply = QMessageBox.question(self, "Confirm Restart",
                                   "Are you sure you want to restart the application?\\n"
                                   "Any unsaved data will be lost.",
                                   QMessageBox.Yes | QMessageBox.No,
                                   QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            QApplication.quit()
    
    @staticmethod
    def show_error(title: str, message: str, parent=None, details: str = None):
        """Convenience method to show error dialog."""
        dialog = ErrorDialog(title, message, parent, details, "Error")
        return dialog.exec()
    
    @staticmethod
    def show_warning(title: str, message: str, parent=None, details: str = None):
        """Convenience method to show warning dialog."""
        dialog = ErrorDialog(title, message, parent, details, "Warning")
        return dialog.exec()
    
    @staticmethod
    def show_critical_error(title: str, message: str, parent=None, details: str = None, 
                          suggest_restart: bool = True):
        """Convenience method to show critical error dialog."""
        dialog = ErrorDialog(title, message, parent, details, "Critical", suggest_restart)
        return dialog.exec()


class AboutDialog(QDialog):
    """About dialog showing application information."""
    
    def __init__(self, parent=None):
        """Initialize about dialog."""
        super().__init__(parent)
        
        self.setWindowTitle("About Crypto Data Management")
        self.setModal(True)
        self.setFixedSize(450, 300)
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup user interface."""
        layout = QVBoxLayout(self)
        
        # Title
        title_label = QLabel("Crypto Data Management System")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Version
        version_label = QLabel("Version 1.0.0")
        version_label.setStyleSheet("font-size: 14px; color: gray;")
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)
        
        # Description
        description = """
A community-friendly application for fetching and managing 
cryptocurrency OHLC data from multiple exchanges.

Features:
• Support for Bybit and Binance public APIs
• Multiple storage formats (SQLite, CSV, Excel)
• Automatic symbol management and caching
• Multi-threaded data fetching with progress tracking
• Rate limiting and error handling
• Cross-platform executable packaging

Built with PySide6 and Python.
        """
        
        description_label = QLabel(description)
        description_label.setWordWrap(True)
        description_label.setAlignment(Qt.AlignLeft)
        description_label.setStyleSheet("margin: 20px 0px;")
        layout.addWidget(description_label)
        
        # License
        license_label = QLabel("Licensed under MIT License")
        license_label.setStyleSheet("font-size: 12px; color: gray;")
        license_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(license_label)
        
        # GitHub link
        github_label = QLabel('<a href="https://github.com/your-repo/crypto-data-management">View on GitHub</a>')
        github_label.setOpenExternalLinks(True)
        github_label.setAlignment(Qt.AlignCenter)
        github_label.setStyleSheet("margin-top: 10px;")
        layout.addWidget(github_label)
        
        # Close button
        button_box = QDialogButtonBox(QDialogButtonBox.Ok)
        button_box.accepted.connect(self.accept)
        layout.addWidget(button_box)