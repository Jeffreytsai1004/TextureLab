#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Configuration manager module for persisting application settings.
"""

import json
import os
from typing import Any, Dict, Optional
from pathlib import Path


class ConfigManager:
    """
    Manages application configuration using JSON file for persistence.
    Stores user preferences, last used paths, and channel settings.
    """
    
    DEFAULT_CONFIG = {
        "last_input_directory": "",
        "last_output_directory": "",
        "last_output_format": "PNG",
        "output_width": 2048,
        "output_height": 2048,
        "channel_settings": {
            "R": {
                "source_channel": "R",
                "inverted": False
            },
            "G": {
                "source_channel": "G",
                "inverted": False
            },
            "B": {
                "source_channel": "B",
                "inverted": False
            },
            "A": {
                "source_channel": "A",
                "inverted": False
            }
        },
        "window_geometry": {
            "width": 1200,
            "height": 800,
            "x": None,
            "y": None
        },
        "batch_mode": False,
        "recent_files": []
    }
    
    def __init__(self, config_file: str = "config.json"):
        """
        Initialize the configuration manager.
        
        Args:
            config_file: Name of the configuration file
        """
        self.config_dir = self._get_config_directory()
        self.config_path = os.path.join(self.config_dir, config_file)
        self.config: Dict[str, Any] = {}
        self._ensure_config_directory()
        self.load()
    
    def _get_config_directory(self) -> str:
        """
        Get the configuration directory path.
        Uses AppData on Windows, ~/.config on Linux/Mac.
        
        Returns:
            Path to the configuration directory
        """
        if os.name == 'nt':  # Windows
            app_data = os.environ.get('APPDATA', '')
            config_dir = os.path.join(app_data, 'TextureLab')
        else:  # Linux/Mac
            home = os.path.expanduser('~')
            config_dir = os.path.join(home, '.config', 'TextureLab')
        
        return config_dir
    
    def _ensure_config_directory(self) -> None:
        """Create the configuration directory if it doesn't exist."""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)
            print(f"Created configuration directory: {self.config_dir}")
    
    def load(self) -> None:
        """Load configuration from file, creating default if not exists."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # Merge with defaults to handle missing keys
                    self.config = self._merge_with_defaults(loaded_config)
                    print(f"Configuration loaded from: {self.config_path}")
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading configuration: {e}")
                self.config = self.DEFAULT_CONFIG.copy()
                self.save()
        else:
            print("No configuration file found, creating default configuration")
            self.config = self.DEFAULT_CONFIG.copy()
            self.save()
    
    def _merge_with_defaults(self, loaded_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge loaded configuration with defaults to handle missing keys.
        
        Args:
            loaded_config: Configuration loaded from file
            
        Returns:
            Merged configuration dictionary
        """
        merged = self.DEFAULT_CONFIG.copy()
        
        for key, value in loaded_config.items():
            if key in merged:
                if isinstance(value, dict) and isinstance(merged[key], dict):
                    # Recursively merge nested dictionaries
                    merged[key] = {**merged[key], **value}
                else:
                    merged[key] = value
        
        return merged
    
    def save(self) -> None:
        """Save current configuration to file."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            print(f"Configuration saved to: {self.config_path}")
        except IOError as e:
            print(f"Error saving configuration: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.
        
        Args:
            key: Configuration key (supports dot notation for nested keys)
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any, auto_save: bool = True) -> None:
        """
        Set a configuration value.
        
        Args:
            key: Configuration key (supports dot notation for nested keys)
            value: Value to set
            auto_save: Whether to automatically save after setting
        """
        keys = key.split('.')
        config = self.config
        
        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
        
        if auto_save:
            self.save()
    
    def get_channel_setting(self, channel: str, setting: str) -> Any:
        """
        Get a channel-specific setting.
        
        Args:
            channel: Channel name (R, G, B, A)
            setting: Setting name (source_channel, inverted)
            
        Returns:
            Setting value
        """
        return self.get(f"channel_settings.{channel}.{setting}")
    
    def set_channel_setting(self, channel: str, setting: str, value: Any) -> None:
        """
        Set a channel-specific setting.
        
        Args:
            channel: Channel name (R, G, B, A)
            setting: Setting name (source_channel, inverted)
            value: Value to set
        """
        self.set(f"channel_settings.{channel}.{setting}", value)
    
    def add_recent_file(self, file_path: str, max_recent: int = 10) -> None:
        """
        Add a file to the recent files list.
        
        Args:
            file_path: Path to the file
            max_recent: Maximum number of recent files to keep
        """
        recent_files = self.config.get('recent_files', [])
        
        # Remove if already exists
        if file_path in recent_files:
            recent_files.remove(file_path)
        
        # Add to the beginning
        recent_files.insert(0, file_path)
        
        # Trim to max size
        recent_files = recent_files[:max_recent]
        
        self.set('recent_files', recent_files)
    
    def get_recent_files(self) -> list:
        """
        Get the list of recent files.
        
        Returns:
            List of recent file paths
        """
        return self.config.get('recent_files', [])
    
    def clear_recent_files(self) -> None:
        """Clear the recent files list."""
        self.set('recent_files', [])
    
    def reset_to_defaults(self) -> None:
        """Reset all configuration to default values."""
        self.config = self.DEFAULT_CONFIG.copy()
        self.save()
        print("Configuration reset to defaults")
    
    def get_window_geometry(self) -> Dict[str, Optional[int]]:
        """
        Get the window geometry settings.
        
        Returns:
            Dictionary with width, height, x, y values
        """
        return self.config.get('window_geometry', self.DEFAULT_CONFIG['window_geometry'])
    
    def set_window_geometry(self, width: int, height: int, x: int, y: int) -> None:
        """
        Save the window geometry.
        
        Args:
            width: Window width
            height: Window height
            x: Window x position
            y: Window y position
        """
        self.set('window_geometry', {
            'width': width,
            'height': height,
            'x': x,
            'y': y
        })


# Global configuration instance
_config_instance: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """
    Get the global configuration manager instance.
    
    Returns:
        ConfigManager instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigManager()
    return _config_instance