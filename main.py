#!/usr/bin/env python3
"""
Crypto Data Management System
A community-friendly GUI application for fetching and managing cryptocurrency data
from multiple exchanges using public APIs.

Features:
- Multi-exchange support (Bybit, Binance, Kraken)
- Multiple storage formats (SQLite, CSV, Excel)
- User-friendly error handling with dialog boxes
- Comprehensive tooltips and help system
- Cross-platform executable packaging
"""

import sys
import os
import logging
import traceback
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from gui.main_window import CryptoDataMainWindow
from gui.dialogs.error_dialog import ErrorDialog


def setup_exception_handler():
    """Setup global exception handler for uncaught exceptions."""
    def handle_exception(exc_type, exc_value, exc_traceback):
        """Handle uncaught exceptions with user-friendly dialog."""
        if issubclass(exc_type, KeyboardInterrupt):
            # Handle Ctrl+C gracefully
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        
        # Log the error
        logger = logging.getLogger("main")
        logger.critical("Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))
        
        # Format exception details
        tb_lines = traceback.format_exception(exc_type, exc_value, exc_traceback)
        details = ''.join(tb_lines)
        
        # Create user-friendly message
        exc_name = exc_type.__name__
        exc_msg = str(exc_value)
        
        title = f"Critical Error - {exc_name}"
        message = (f"A critical error occurred that may cause the application to become unstable:\\n\\n"
                  f"{exc_msg}\\n\\n"
                  f"It is recommended to restart the application to ensure proper functionality.")
        
        # Show error dialog
        try:
            ErrorDialog.show_critical_error(title, message, None, details, suggest_restart=True)
        except:
            # Fallback to basic message box if ErrorDialog fails
            QMessageBox.critical(None, title, f"{message}\\n\\nTechnical details:\\n{details}")
    
    # Set the exception handler
    sys.excepthook = handle_exception


def setup_logging():
    """Setup application logging."""
    # Create logs directory
    logs_dir = os.path.join(os.path.dirname(__file__), "logs")
    os.makedirs(logs_dir, exist_ok=True)
    
    # Setup root logger
    from datetime import datetime
    log_filename = os.path.join(logs_dir, f"app_{datetime.now().strftime('%Y%m%d')}.log")
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Log startup
    logger = logging.getLogger("main")
    logger.info("=" * 60)
    logger.info("Crypto Data Management System starting...")
    logger.info(f"Python version: {sys.version}")
    logger.info(f"Platform: {sys.platform}")
    logger.info(f"Application directory: {os.path.dirname(__file__)}")
    logger.info("=" * 60)


def main():
    """Main entry point for the application."""
    try:
        # Setup logging first
        setup_logging()
        logger = logging.getLogger("main")
        
        # Setup exception handling
        setup_exception_handler()
        
        # Enable high DPI support (automatic in Qt 6)
        # Note: High DPI scaling is enabled by default in Qt 6+
        pass
        
        # Create application
        app = QApplication(sys.argv)
        app.setApplicationName("Crypto Data Management System")
        app.setApplicationVersion("1.0.0")
        app.setOrganizationName("CryptoDataManagement")
        app.setOrganizationDomain("cryptodatamanagement.com")
        
        # Set application properties
        app.setQuitOnLastWindowClosed(True)
        
        logger.info("Creating main window...")
        
        # Create and show main window
        try:
            window = CryptoDataMainWindow()
            window.show()
            
            logger.info("Main window created and shown successfully")
            logger.info("Application ready for user interaction")
            
        except Exception as e:
            logger.critical(f"Failed to create main window: {str(e)}", exc_info=True)
            
            # Show critical error dialog
            ErrorDialog.show_critical_error(
                "Startup Error",
                f"Failed to initialize the application:\\n\\n{str(e)}\\n\\n"
                f"Please check the log files for detailed error information.",
                None,
                traceback.format_exc(),
                suggest_restart=False
            )
            
            return 1
        
        # Start the application event loop
        logger.info("Starting Qt application event loop...")
        exit_code = app.exec()
        
        logger.info(f"Application exiting with code: {exit_code}")
        return exit_code
        
    except Exception as e:
        # Fallback error handling for critical startup failures
        try:
            logger = logging.getLogger("main")
            logger.critical(f"Critical startup error: {str(e)}", exc_info=True)
        except:
            print(f"Critical startup error: {str(e)}")
            traceback.print_exc()
        
        # Try to show error dialog
        try:
            # Create minimal app for error dialog
            if 'app' not in locals():
                app = QApplication(sys.argv) if not QApplication.instance() else QApplication.instance()
            
            QMessageBox.critical(
                None, 
                "Critical Startup Error",
                f"The application failed to start due to a critical error:\\n\\n"
                f"{str(e)}\\n\\n"
                f"Please check your Python installation and try again."
            )
        except:
            print("Failed to show error dialog. Check console output for details.")
        
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)