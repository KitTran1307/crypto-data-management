"""
Configuration manager for handling application settings and preferences.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime


class ConfigManager:
    """Manages application configuration and settings."""
    
    def __init__(self, config_file: str = "config.json"):
        """
        Initialize configuration manager.
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
        self.logger = logging.getLogger("config_manager")
        
        # Default configuration
        self.default_config = {
            "version": "1.0.0",
            "created": datetime.now().isoformat(),
            
            # API Settings
            "api": {
                "priority_order": ["Bybit", "Binance", "Kraken"],
                "rate_limits": {
                    "bybit": 10,
                    "binance": 20,
                    "kraken": 1
                },
                "timeout_seconds": 30,
                "retry_attempts": 3
            },
            
            # Symbol Management
            "symbols": {
                "auto_refresh": True,
                "refresh_interval_hours": 24,
                "cache_expiry_hours": 24,
                "exclude_list": []
            },
            
            # Data Fetching
            "data_fetching": {
                "default_interval": "1h",
                "default_period_days": 365,
                "default_storage_format": "sqlite",
                "default_storage_mode": "overwrite",
                "max_concurrent_symbols": 5,
                "batch_size": 1000
            },
            
            # Storage Settings
            "storage": {
                "data_directory": "data",
                "compress_csv": True,
                "compression_threshold_mb": 1.0,
                "single_file_per_symbol": True,
                "auto_backup": False
            },
            
            # GUI Settings
            "gui": {
                "window_geometry": None,
                "window_state": None,
                "current_tab": 0,
                "theme": "default",
                "font_size": 10,
                "auto_scroll_logs": True
            },
            
            # Logging
            "logging": {
                "level": "INFO",
                "max_log_files": 10,
                "max_log_size_mb": 10,
                "console_output": True
            },
            
            # Scheduler
            "scheduler": {
                "enabled": False,
                "tasks": []
            }
        }
        
        # Load configuration
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # Merge with defaults to ensure all keys exist
                merged_config = self._merge_configs(self.default_config, config)
                
                self.logger.info(f"Configuration loaded from {self.config_file}")
                return merged_config
            else:
                self.logger.info("No configuration file found, using defaults")
                return self.default_config.copy()
                
        except Exception as e:
            self.logger.error(f"Error loading configuration: {str(e)}")
            self.logger.info("Using default configuration")
            return self.default_config.copy()
    
    def _merge_configs(self, default: Dict[str, Any], loaded: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively merge loaded config with defaults."""
        merged = default.copy()
        
        for key, value in loaded.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self._merge_configs(merged[key], value)
            else:
                merged[key] = value
        
        return merged
    
    def save_config(self):
        """Save current configuration to file."""
        try:
            # Update last modified timestamp
            self.config["last_modified"] = datetime.now().isoformat()
            
            # Ensure directory exists
            config_dir = os.path.dirname(self.config_file)
            if config_dir and not os.path.exists(config_dir):
                os.makedirs(config_dir, exist_ok=True)
            
            # Save to file
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Configuration saved to {self.config_file}")
            
        except Exception as e:
            self.logger.error(f"Error saving configuration: {str(e)}")
    
    def get(self, key_path: str, default=None) -> Any:
        """
        Get configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path to config value (e.g., 'api.timeout_seconds')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        try:
            keys = key_path.split('.')
            value = self.config
            
            for key in keys:
                if isinstance(value, dict) and key in value:
                    value = value[key]
                else:
                    return default
            
            return value
            
        except Exception:
            return default
    
    def set(self, key_path: str, value: Any):
        """
        Set configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path to config value
            value: Value to set
        """
        try:
            keys = key_path.split('.')
            config_ref = self.config
            
            # Navigate to parent of target key
            for key in keys[:-1]:
                if key not in config_ref:
                    config_ref[key] = {}
                config_ref = config_ref[key]
            
            # Set the value
            config_ref[keys[-1]] = value
            
            self.logger.debug(f"Configuration updated: {key_path} = {value}")
            
        except Exception as e:
            self.logger.error(f"Error setting configuration {key_path}: {str(e)}")
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """Get entire configuration section."""
        return self.config.get(section, {})
    
    def set_section(self, section: str, values: Dict[str, Any]):
        """Set entire configuration section."""
        self.config[section] = values
        self.logger.debug(f"Configuration section updated: {section}")
    
    def export_config(self, file_path: str) -> bool:
        """
        Export configuration to specified file.
        
        Args:
            file_path: Path to export file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Configuration exported to {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting configuration: {str(e)}")
            return False
    
    def import_config(self, file_path: str) -> bool:
        """
        Import configuration from specified file.
        
        Args:
            file_path: Path to import file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not os.path.exists(file_path):
                self.logger.error(f"Configuration file not found: {file_path}")
                return False
            
            with open(file_path, 'r', encoding='utf-8') as f:
                imported_config = json.load(f)
            
            # Merge with current config
            self.config = self._merge_configs(self.default_config, imported_config)
            
            self.logger.info(f"Configuration imported from {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error importing configuration: {str(e)}")
            return False
    
    def reset_to_defaults(self):
        """Reset configuration to default values."""
        self.config = self.default_config.copy()
        self.config["created"] = datetime.now().isoformat()
        self.logger.info("Configuration reset to defaults")
    
    def validate_config(self) -> Dict[str, Any]:
        """
        Validate current configuration.
        
        Returns:
            Dictionary with validation results
        """
        issues = []
        warnings = []
        
        try:
            # Validate API settings
            api_config = self.get_section("api")
            if not api_config.get("priority_order"):
                issues.append("API priority order is empty")
            
            # Validate storage settings
            storage_config = self.get_section("storage")
            data_dir = storage_config.get("data_directory", "data")
            if not data_dir:
                issues.append("Data directory not specified")
            
            # Validate data fetching settings
            fetch_config = self.get_section("data_fetching")
            if fetch_config.get("default_period_days", 0) <= 0:
                issues.append("Default period days must be positive")
            
            # Check for deprecated settings
            if "old_setting" in self.config:
                warnings.append("Configuration contains deprecated settings")
            
        except Exception as e:
            issues.append(f"Configuration validation error: {str(e)}")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings
        }
    
    def get_config_info(self) -> Dict[str, Any]:
        """Get information about current configuration."""
        return {
            "file_path": self.config_file,
            "file_exists": os.path.exists(self.config_file),
            "version": self.config.get("version", "Unknown"),
            "created": self.config.get("created", "Unknown"),
            "last_modified": self.config.get("last_modified", "Never"),
            "sections": list(self.config.keys()),
            "file_size": os.path.getsize(self.config_file) if os.path.exists(self.config_file) else 0
        }