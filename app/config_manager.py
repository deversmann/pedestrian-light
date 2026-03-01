"""Configuration management for the pedestrian light controller."""

import os
import yaml
import threading
from typing import Dict, Any
from pathlib import Path

from .models import OperatingMode, ModeConfig


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""
    pass


class ConfigManager:
    """Manages loading, saving, and validating configuration."""

    DEFAULT_CONFIG = {
        'current_mode': 5,
        'modes': {
            'mode_2': {
                'steady': True,
                'blink_on': 0.5,
                'blink_off': 0.5,
            },
            'mode_3': {
                'steady': True,
                'blink_on': 0.5,
                'blink_off': 0.5,
            },
            'mode_4': {
                'hand_duration': 30.0,
                'man_duration': 15.0,
                'hand_blink': False,
                'man_blink': False,
                'hand_blink_on': 0.5,
                'hand_blink_off': 0.5,
                'man_blink_on': 0.5,
                'man_blink_off': 0.5,
            },
            'mode_5': {
                'man_duration': 15.0,
                'hand_blink_duration': 15.0,
                'hand_solid_duration': 30.0,
                'blink_on': 0.5,
                'blink_off': 0.5,
            },
        },
        'server': {
            'host': '0.0.0.0',
            'port': 5000,
            'debug': False,
        },
        'gpio': {
            'hand_pin': 6,
            'man_pin': 22,
        },
    }

    def __init__(self, config_file: str):
        """Initialize config manager.

        Args:
            config_file: Path to the YAML configuration file
        """
        self.config_file = Path(config_file)
        self._lock = threading.Lock()
        self._config = None
        self.load_config()

    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default if not exists.

        Returns:
            Configuration dictionary
        """
        with self._lock:
            if self.config_file.exists():
                try:
                    with open(self.config_file, 'r') as f:
                        self._config = yaml.safe_load(f)
                    self.validate_config(self._config)
                except (yaml.YAMLError, ConfigValidationError) as e:
                    print(f"Error loading config: {e}")
                    print("Using default configuration")
                    self._config = self.DEFAULT_CONFIG.copy()
            else:
                print(f"Config file not found, creating default at {self.config_file}")
                self._config = self.DEFAULT_CONFIG.copy()
                self.save_config()

            return self._config.copy()

    def save_config(self) -> None:
        """Save current configuration to file."""
        with self._lock:
            # Ensure parent directory exists
            self.config_file.parent.mkdir(parents=True, exist_ok=True)

            with open(self.config_file, 'w') as f:
                yaml.dump(self._config, f, default_flow_style=False, sort_keys=False)

    def get_config(self) -> Dict[str, Any]:
        """Get a copy of the current configuration.

        Returns:
            Configuration dictionary
        """
        with self._lock:
            return self._config.copy()

    def get_mode_config(self, mode: OperatingMode) -> ModeConfig:
        """Get configuration for a specific mode.

        Args:
            mode: The operating mode

        Returns:
            ModeConfig object for the mode
        """
        with self._lock:
            mode_key = f'mode_{mode.value}'
            mode_data = self._config.get('modes', {}).get(mode_key, {})
            return ModeConfig(**mode_data)

    def update_mode_config(self, mode: OperatingMode, config: Dict[str, Any]) -> None:
        """Update configuration for a specific mode.

        Args:
            mode: The operating mode
            config: New configuration values

        Raises:
            ConfigValidationError: If validation fails
        """
        with self._lock:
            mode_key = f'mode_{mode.value}'

            # Validate the new config
            temp_config = self._config.copy()
            if 'modes' not in temp_config:
                temp_config['modes'] = {}
            temp_config['modes'][mode_key] = config

            self.validate_config(temp_config)

            # If validation passes, update and save
            self._config['modes'][mode_key] = config
            self.save_config()

    def set_current_mode(self, mode: OperatingMode) -> None:
        """Set the current operating mode.

        Args:
            mode: The operating mode to set
        """
        with self._lock:
            self._config['current_mode'] = mode.value
            self.save_config()

    def get_current_mode(self) -> OperatingMode:
        """Get the current operating mode.

        Returns:
            Current OperatingMode
        """
        with self._lock:
            mode_value = self._config.get('current_mode', 5)
            return OperatingMode(mode_value)

    def get_gpio_pins(self) -> Dict[str, int]:
        """Get GPIO pin configuration.

        Returns:
            Dictionary with 'hand_pin' and 'man_pin' keys
        """
        with self._lock:
            return self._config.get('gpio', {'hand_pin': 6, 'man_pin': 22}).copy()

    def get_server_config(self) -> Dict[str, Any]:
        """Get server configuration.

        Returns:
            Dictionary with server settings
        """
        with self._lock:
            return self._config.get('server', {'host': '0.0.0.0', 'port': 5000}).copy()

    @staticmethod
    def validate_config(config: Dict[str, Any]) -> None:
        """Validate configuration values.

        Args:
            config: Configuration dictionary to validate

        Raises:
            ConfigValidationError: If validation fails
        """
        # Validate current mode
        current_mode = config.get('current_mode')
        if current_mode is not None:
            if not isinstance(current_mode, int) or current_mode < 1 or current_mode > 5:
                raise ConfigValidationError(f"Invalid mode: {current_mode}. Must be 1-5")

        # Validate mode configurations
        modes = config.get('modes', {})
        for mode_key, mode_config in modes.items():
            ConfigManager._validate_mode_config(mode_key, mode_config)

    @staticmethod
    def _validate_mode_config(mode_key: str, config: Dict[str, Any]) -> None:
        """Validate a mode-specific configuration.

        Args:
            mode_key: Mode identifier (e.g., 'mode_2')
            config: Mode configuration dictionary

        Raises:
            ConfigValidationError: If validation fails
        """
        # Validate duration values
        duration_fields = [
            'hand_duration', 'man_duration', 'hand_blink_duration',
            'hand_solid_duration', 'man_duration'
        ]
        for field in duration_fields:
            if field in config:
                value = config[field]
                if not isinstance(value, (int, float)) or value <= 0 or value >= 3600:
                    raise ConfigValidationError(
                        f"{mode_key}.{field}: Must be > 0 and < 3600 seconds, got {value}"
                    )

        # Validate blink interval values
        blink_fields = [
            'blink_on', 'blink_off', 'hand_blink_on', 'hand_blink_off',
            'man_blink_on', 'man_blink_off'
        ]
        for field in blink_fields:
            if field in config:
                value = config[field]
                if not isinstance(value, (int, float)) or value < 0.1 or value > 5.0:
                    raise ConfigValidationError(
                        f"{mode_key}.{field}: Must be 0.1-5.0 seconds, got {value}"
                    )

        # Validate boolean fields
        boolean_fields = ['steady', 'hand_blink', 'man_blink']
        for field in boolean_fields:
            if field in config:
                value = config[field]
                if not isinstance(value, bool):
                    raise ConfigValidationError(
                        f"{mode_key}.{field}: Must be boolean, got {type(value)}"
                    )
