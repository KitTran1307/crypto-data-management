"""
API Status tab for monitoring exchange connections and status.
"""

import logging
from typing import Dict, Any
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QGroupBox, QComboBox, QHeaderView, QMessageBox
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor

from api.api_manager import APIManager
from api.base_client import ConnectionStatus


class APIStatusTab(QWidget):
    """Tab for displaying and managing API connection status."""
    
    # Signals
    connection_test_requested = Signal()
    priority_changed = Signal(list)
    
    def __init__(self, api_manager: APIManager):
        """
        Initialize API status tab.
        
        Args:
            api_manager: API manager instance
        """
        super().__init__()
        
        self.api_manager = api_manager
        self.logger = logging.getLogger("api_status_tab")
        
        self._setup_ui()
        self._connect_signals()
        
        # Auto-refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self._refresh_status)
        self.refresh_timer.start(5000)  # Refresh every 5 seconds
        
        # Initial status update
        self._refresh_status()
    
    def _setup_ui(self):
        """Setup user interface."""
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Title
        title_label = QLabel("Exchange API Connection Status")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title_label)
        
        # Control panel
        control_group = QGroupBox("Connection Control")
        control_layout = QHBoxLayout(control_group)
        
        # Test connections button
        self.test_button = QPushButton("🔄 Test All Connections")
        self.test_button.setToolTip("Test connections to all exchanges")
        self.test_button.clicked.connect(self._test_connections)
        control_layout.addWidget(self.test_button)
        
        # Retry failed button
        self.retry_button = QPushButton("🔁 Retry Failed")
        self.retry_button.setToolTip("Retry connections for failed exchanges")
        self.retry_button.clicked.connect(self._retry_failed)
        control_layout.addWidget(self.retry_button)
        
        control_layout.addStretch()
        
        # Auto-refresh toggle
        self.auto_refresh_button = QPushButton("⏸️ Pause Auto-Refresh")
        self.auto_refresh_button.setToolTip("Toggle automatic status refresh")
        self.auto_refresh_button.clicked.connect(self._toggle_auto_refresh)
        control_layout.addWidget(self.auto_refresh_button)
        
        layout.addWidget(control_group)
        
        # Priority management
        priority_group = QGroupBox("API Priority Order")
        priority_layout = QHBoxLayout(priority_group)
        
        priority_layout.addWidget(QLabel("Primary Exchange:"))
        
        self.primary_combo = QComboBox()
        self.primary_combo.addItems(["Bybit", "Binance"])
        self.primary_combo.setToolTip("Select primary exchange for data fetching")
        self.primary_combo.currentTextChanged.connect(self._update_priority)
        priority_layout.addWidget(self.primary_combo)
        
        priority_layout.addStretch()
        
        # Reset priority button
        reset_priority_button = QPushButton("🔄 Reset to Default")
        reset_priority_button.setToolTip("Reset priority to default order (Bybit → Binance)")
        reset_priority_button.clicked.connect(self._reset_priority)
        priority_layout.addWidget(reset_priority_button)
        
        layout.addWidget(priority_group)
        
        # Status table
        self._create_status_table()
        layout.addWidget(self.status_table)
        
        # Status summary
        self.summary_label = QLabel("Status: Checking connections...")
        self.summary_label.setStyleSheet("font-weight: bold; padding: 5px;")
        layout.addWidget(self.summary_label)
        
        # Last update label
        self.last_update_label = QLabel("Last updated: Never")
        self.last_update_label.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(self.last_update_label)
    
    def _create_status_table(self):
        """Create and setup status table."""
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(8)
        
        headers = [
            "Exchange", "Status", "Last Request", "Success Rate", 
            "Total Requests", "Last Error", "Error Time", "Actions"
        ]
        self.status_table.setHorizontalHeaderLabels(headers)
        
        # Setup table properties
        self.status_table.setAlternatingRowColors(True)
        self.status_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.status_table.verticalHeader().setVisible(False)
        
        # Adjust column widths
        header = self.status_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)  # Exchange
        header.setSectionResizeMode(1, QHeaderView.Fixed)  # Status
        header.setSectionResizeMode(2, QHeaderView.Stretch)  # Last Request
        header.setSectionResizeMode(3, QHeaderView.Fixed)  # Success Rate
        header.setSectionResizeMode(4, QHeaderView.Fixed)  # Total Requests
        header.setSectionResizeMode(5, QHeaderView.Stretch)  # Last Error
        header.setSectionResizeMode(6, QHeaderView.Stretch)  # Error Time
        header.setSectionResizeMode(7, QHeaderView.Fixed)  # Actions
        
        # Set column widths
        self.status_table.setColumnWidth(0, 100)  # Exchange
        self.status_table.setColumnWidth(1, 100)  # Status
        self.status_table.setColumnWidth(3, 80)   # Success Rate
        self.status_table.setColumnWidth(4, 100)  # Total Requests
        self.status_table.setColumnWidth(7, 100)  # Actions
    
    def _connect_signals(self):
        """Connect API manager signals."""
        self.api_manager.status_updated.connect(self._on_status_updated)
        self.api_manager.all_connections_failed.connect(self._on_all_failed)
    
    def _refresh_status(self):
        """Refresh status display."""
        try:
            # Get status from all clients
            all_status = self.api_manager.get_all_status()
            
            # Update table
            self.status_table.setRowCount(len(all_status))
            
            connected_count = 0
            total_count = len(all_status)
            
            for row, (exchange, status_info) in enumerate(all_status.items()):
                # Exchange name
                self.status_table.setItem(row, 0, QTableWidgetItem(exchange))
                
                # Status with color coding
                status_item = QTableWidgetItem(status_info['status'])
                if status_info['status'] == ConnectionStatus.CONNECTED.value:
                    status_item.setBackground(QColor(144, 238, 144))  # Light green
                    connected_count += 1
                elif status_info['status'] == ConnectionStatus.FAILED.value:
                    status_item.setBackground(QColor(255, 182, 193))  # Light red
                elif status_info['status'] == ConnectionStatus.TIMEOUT.value:
                    status_item.setBackground(QColor(255, 255, 0))    # Yellow
                elif status_info['status'] == ConnectionStatus.RATE_LIMITED.value:
                    status_item.setBackground(QColor(255, 165, 0))    # Orange
                else:
                    status_item.setBackground(QColor(211, 211, 211))  # Light gray
                
                self.status_table.setItem(row, 1, status_item)
                
                # Last request time
                if status_info['last_request_time']:
                    last_request = datetime.fromtimestamp(status_info['last_request_time'])
                    last_request_str = last_request.strftime("%H:%M:%S")
                else:
                    last_request_str = "Never"
                self.status_table.setItem(row, 2, QTableWidgetItem(last_request_str))
                
                # Success rate
                success_rate = f"{status_info['success_rate']:.1f}%"
                self.status_table.setItem(row, 3, QTableWidgetItem(success_rate))
                
                # Total requests
                total_requests = str(status_info['request_count'])
                self.status_table.setItem(row, 4, QTableWidgetItem(total_requests))
                
                # Last error
                last_error = status_info['last_error'] or "None"
                if len(last_error) > 50:
                    last_error = last_error[:47] + "..."
                self.status_table.setItem(row, 5, QTableWidgetItem(last_error))
                
                # Error time
                if status_info['last_error_time']:
                    error_time = datetime.fromisoformat(status_info['last_error_time'])
                    error_time_str = error_time.strftime("%H:%M:%S")
                else:
                    error_time_str = "None"
                self.status_table.setItem(row, 6, QTableWidgetItem(error_time_str))
                
                # Actions button
                action_button = QPushButton("Test")
                action_button.setToolTip(f"Test connection to {exchange}")
                action_button.clicked.connect(lambda checked, ex=exchange: self._test_single_connection(ex))
                self.status_table.setCellWidget(row, 7, action_button)
            
            # Update summary
            if connected_count == total_count:
                summary_text = f"✅ All exchanges connected ({connected_count}/{total_count})"
                summary_style = "color: green; font-weight: bold; padding: 5px;"
            elif connected_count > 0:
                summary_text = f"⚠️ Partial connection ({connected_count}/{total_count})"
                summary_style = "color: orange; font-weight: bold; padding: 5px;"
            else:
                summary_text = f"❌ All connections failed (0/{total_count})"
                summary_style = "color: red; font-weight: bold; padding: 5px;"
            
            self.summary_label.setText(summary_text)
            self.summary_label.setStyleSheet(summary_style)
            
            # Update last update time
            self.last_update_label.setText(f"Last updated: {datetime.now().strftime('%H:%M:%S')}")
            
            # Update primary combo box
            current_priority = self.api_manager.priority_order
            if current_priority:
                self.primary_combo.setCurrentText(current_priority[0])
            
        except Exception as e:
            self.logger.error(f"Error refreshing status: {str(e)}")
    
    def _test_connections(self):
        """Test connections to all exchanges."""
        try:
            self.test_button.setEnabled(False)
            self.test_button.setText("🔄 Testing...")
            
            # Test all connections
            self.api_manager.test_all_connections()
            
            self.test_button.setText("🔄 Test All Connections")
            self.test_button.setEnabled(True)
            
        except Exception as e:
            self.logger.error(f"Error testing connections: {str(e)}")
            self.test_button.setText("🔄 Test All Connections")
            self.test_button.setEnabled(True)
    
    def _test_single_connection(self, exchange: str):
        """Test connection to single exchange."""
        try:
            client = self.api_manager.get_client_by_name(exchange)
            if client:
                success = client.test_connection()
                if success:
                    QMessageBox.information(self, "Connection Test", 
                                          f"✅ Connection to {exchange} successful!")
                else:
                    error_msg = client.last_error or "Unknown error"
                    QMessageBox.warning(self, "Connection Test", 
                                      f"❌ Connection to {exchange} failed:\n{error_msg}")
        except Exception as e:
            self.logger.error(f"Error testing {exchange} connection: {str(e)}")
            QMessageBox.critical(self, "Connection Test", 
                               f"Error testing {exchange}: {str(e)}")
    
    def _retry_failed(self):
        """Retry connections for failed exchanges."""
        try:
            all_status = self.api_manager.get_all_status()
            failed_exchanges = [
                exchange for exchange, status in all_status.items()
                if status['status'] != ConnectionStatus.CONNECTED.value
            ]
            
            if not failed_exchanges:
                QMessageBox.information(self, "Retry Failed", "No failed connections to retry.")
                return
            
            self.retry_button.setEnabled(False)
            self.retry_button.setText("🔁 Retrying...")
            
            # Test failed connections
            for exchange in failed_exchanges:
                client = self.api_manager.get_client_by_name(exchange)
                if client:
                    client.test_connection()
            
            self.retry_button.setText("🔁 Retry Failed")
            self.retry_button.setEnabled(True)
            
            # Refresh status
            self._refresh_status()
            
        except Exception as e:
            self.logger.error(f"Error retrying failed connections: {str(e)}")
            self.retry_button.setText("🔁 Retry Failed")
            self.retry_button.setEnabled(True)
    
    def _toggle_auto_refresh(self):
        """Toggle auto-refresh timer."""
        if self.refresh_timer.isActive():
            self.refresh_timer.stop()
            self.auto_refresh_button.setText("▶️ Resume Auto-Refresh")
            self.auto_refresh_button.setToolTip("Resume automatic status refresh")
        else:
            self.refresh_timer.start(5000)
            self.auto_refresh_button.setText("⏸️ Pause Auto-Refresh")
            self.auto_refresh_button.setToolTip("Pause automatic status refresh")
    
    def _update_priority(self):
        """Update API priority order."""
        try:
            primary_exchange = self.primary_combo.currentText()
            
            # Create new priority order with selected exchange first
            exchanges = ["Bybit", "Binance"]
            new_priority = [primary_exchange]
            
            for exchange in exchanges:
                if exchange != primary_exchange:
                    new_priority.append(exchange)
            
            # Update API manager
            self.api_manager.set_priority_order(new_priority)
            
            self.logger.info(f"Updated priority order: {new_priority}")
            
        except Exception as e:
            self.logger.error(f"Error updating priority: {str(e)}")
    
    def _reset_priority(self):
        """Reset priority to default order."""
        try:
            default_priority = ["Bybit", "Binance"]
            self.api_manager.set_priority_order(default_priority)
            self.primary_combo.setCurrentText("Bybit")
            
            QMessageBox.information(self, "Priority Reset", 
                                  "Priority order reset to default: Bybit → Binance")
            
        except Exception as e:
            self.logger.error(f"Error resetting priority: {str(e)}")
    
    def _on_status_updated(self, exchange: str, status_info: Dict[str, Any]):
        """Handle status update signal."""
        # Status will be updated on next refresh cycle
        pass
    
    def _on_all_failed(self, error_messages: list):
        """Handle all connections failed signal."""
        self.summary_label.setText("❌ All connections failed!")
        self.summary_label.setStyleSheet("color: red; font-weight: bold; padding: 5px;")
    
    def get_connection_summary(self) -> Dict[str, Any]:
        """Get connection summary for other components."""
        all_status = self.api_manager.get_all_status()
        
        connected = sum(1 for status in all_status.values() 
                       if status['status'] == ConnectionStatus.CONNECTED.value)
        total = len(all_status)
        
        return {
            'connected_count': connected,
            'total_count': total,
            'all_connected': connected == total,
            'none_connected': connected == 0,
            'priority_order': self.api_manager.priority_order
        }