"""
About dialog showing application information, version, and credits.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QDialogButtonBox, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon, QPixmap


class AboutDialog(QDialog):
    """About dialog showing application information."""
    
    def __init__(self, parent=None):
        """Initialize about dialog."""
        super().__init__(parent)
        
        self.setWindowTitle("About - Crypto Data Management System")
        self.setModal(True)
        self.setFixedSize(500, 600)
        
        # Set window icon (if available)
        try:
            self.setWindowIcon(QIcon("assets/icon.ico"))
        except:
            pass
        
        self._setup_ui()
        self._apply_styling()
    
    def _setup_ui(self):
        """Setup user interface."""
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Logo/Icon section
        icon_frame = QFrame()
        icon_layout = QVBoxLayout(icon_frame)
        
        # Application icon (placeholder)
        icon_label = QLabel("📊")
        icon_label.setStyleSheet("""
            font-size: 64px; 
            color: #007bff; 
            background: #f8f9fa; 
            border: 2px solid #007bff; 
            border-radius: 50px; 
            padding: 20px;
            margin: 10px;
        """)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setFixedSize(100, 100)
        icon_label.setToolTip("Crypto Data Management System")
        icon_layout.addWidget(icon_label, alignment=Qt.AlignCenter)
        
        layout.addWidget(icon_frame)
        
        # Title and version
        title_label = QLabel("Crypto Data Management System")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #007bff; margin-bottom: 5px;")
        layout.addWidget(title_label)
        
        version_label = QLabel("Version 1.0.0")
        version_font = QFont()
        version_font.setPointSize(12)
        version_label.setFont(version_font)
        version_label.setAlignment(Qt.AlignCenter)
        version_label.setStyleSheet("color: #6c757d; margin-bottom: 20px;")
        layout.addWidget(version_label)
        
        # Description section
        description_frame = QFrame()
        description_frame.setFrameStyle(QFrame.StyledPanel)
        description_layout = QVBoxLayout(description_frame)
        
        description_title = QLabel("Description")
        description_title.setFont(QFont("Arial", 12, QFont.Bold))
        description_title.setStyleSheet("color: #495057; margin-bottom: 10px;")
        description_layout.addWidget(description_title)
        
        description_text = """A community-friendly GUI application for fetching and managing cryptocurrency OHLC (Open, High, Low, Close) data from multiple exchanges.

Built with modern Python technologies and designed for traders, analysts, and researchers who need reliable access to historical cryptocurrency market data."""
        
        description_label = QLabel(description_text)
        description_label.setWordWrap(True)
        description_label.setAlignment(Qt.AlignJustify)
        description_label.setStyleSheet("color: #6c757d; line-height: 1.4;")
        description_layout.addWidget(description_label)
        
        layout.addWidget(description_frame)
        
        # Features section
        features_frame = QFrame()
        features_frame.setFrameStyle(QFrame.StyledPanel)
        features_layout = QVBoxLayout(features_frame)
        
        features_title = QLabel("Key Features")
        features_title.setFont(QFont("Arial", 12, QFont.Bold))
        features_title.setStyleSheet("color: #495057; margin-bottom: 10px;")
        features_layout.addWidget(features_title)
        
        features_list = [
            "🔗 Multi-Exchange Support (Bybit, Binance)",
            "💾 Multiple Storage Formats (SQLite, CSV, Excel)",
            "📊 Symbol Management with Smart Caching",
            "🔄 Multi-threaded Data Fetching",
            "⚡ Rate Limiting and Error Handling",
            "📈 Historical Data with Multiple Timeframes",
            "🖥️ Cross-platform Executable Packaging",
            "🔧 Comprehensive Configuration System"
        ]
        
        for feature in features_list:
            feature_label = QLabel(feature)
            feature_label.setStyleSheet("color: #495057; margin: 2px 0px; padding-left: 10px;")
            features_layout.addWidget(feature_label)
        
        layout.addWidget(features_frame)
        
        # Technical info section
        tech_frame = QFrame()
        tech_frame.setFrameStyle(QFrame.StyledPanel)
        tech_layout = QVBoxLayout(tech_frame)
        
        tech_title = QLabel("Technical Information")
        tech_title.setFont(QFont("Arial", 12, QFont.Bold))
        tech_title.setStyleSheet("color: #495057; margin-bottom: 10px;")
        tech_layout.addWidget(tech_title)
        
        tech_info = [
            "Built with: PySide6 (Qt for Python)",
            "Language: Python 3.8+",
            "License: MIT License",
            "Platform: Windows, macOS, Linux"
        ]
        
        for info in tech_info:
            info_label = QLabel(info)
            info_label.setStyleSheet("color: #6c757d; margin: 2px 0px; padding-left: 10px; font-family: 'Consolas', monospace;")
            tech_layout.addWidget(info_label)
        
        layout.addWidget(tech_frame)
        
        # Links section
        links_layout = QHBoxLayout()
        
        # GitHub link
        github_label = QLabel('<a href="https://github.com/your-repo/crypto-data-management" style="color: #007bff; text-decoration: none;">📖 Documentation</a>')
        github_label.setOpenExternalLinks(True)
        github_label.setAlignment(Qt.AlignCenter)
        github_label.setToolTip("Open project documentation on GitHub")
        links_layout.addWidget(github_label)
        
        # Support link
        support_label = QLabel('<a href="https://github.com/your-repo/crypto-data-management/issues" style="color: #28a745; text-decoration: none;">🐛 Report Issues</a>')
        support_label.setOpenExternalLinks(True)
        support_label.setAlignment(Qt.AlignCenter)
        support_label.setToolTip("Report bugs or request features")
        links_layout.addWidget(support_label)
        
        layout.addLayout(links_layout)
        
        # Copyright
        copyright_label = QLabel("© 2024 Crypto Data Management System\\nMIT License")
        copyright_label.setAlignment(Qt.AlignCenter)
        copyright_label.setStyleSheet("color: #6c757d; font-size: 10px; margin-top: 10px;")
        layout.addWidget(copyright_label)
        
        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        close_btn.setDefault(True)
        close_btn.setMinimumWidth(100)
        close_btn.setToolTip("Close this dialog")
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def _apply_styling(self):
        """Apply custom styling to dialog."""
        self.setStyleSheet("""
            QDialog {
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 8px;
            }
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #e9ecef;
                border-radius: 6px;
                padding: 15px;
                margin: 5px 0px;
            }
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QPushButton:pressed {
                background-color: #004085;
            }
            QLabel {
                color: #212529;
            }
        """)