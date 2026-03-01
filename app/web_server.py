"""Web server for pedestrian light controller."""

from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
from typing import Optional

from .models import OperatingMode, StatusUpdate, ModeConfig
from .gpio_controller import GPIOController
from .config_manager import ConfigManager, ConfigValidationError


class WebServer:
    """Flask web server with SocketIO support."""

    def __init__(self, config_manager: ConfigManager):
        """Initialize web server.

        Args:
            config_manager: Configuration manager instance
        """
        self.config_manager = config_manager
        self.app = Flask(__name__, static_folder='../static', template_folder='../templates')
        self.app.config['SECRET_KEY'] = 'pedestrian-light-secret-key'

        # Initialize SocketIO with eventlet
        self.socketio = SocketIO(self.app, cors_allowed_origins="*", async_mode='eventlet')

        # Initialize GPIO controller
        gpio_pins = config_manager.get_gpio_pins()
        self.gpio_controller = GPIOController(
            hand_pin=gpio_pins['hand_pin'],
            man_pin=gpio_pins['man_pin'],
            status_callback=self._on_status_change
        )

        # Set up routes
        self._setup_routes()
        self._setup_socketio()

        # Last status for change detection
        self.last_status = None

    def _setup_routes(self):
        """Set up HTTP routes."""

        @self.app.route('/')
        def index():
            """Serve the main web interface."""
            return render_template('index.html')

        @self.app.route('/api/status', methods=['GET'])
        def get_status():
            """Get current system status."""
            status = self.gpio_controller.get_current_state()
            return jsonify(status.to_dict())

        @self.app.route('/api/config', methods=['GET'])
        def get_config():
            """Get current configuration."""
            config = self.config_manager.get_config()
            return jsonify(config)

        @self.app.route('/api/config', methods=['POST'])
        def update_config():
            """Update configuration for a specific mode."""
            try:
                data = request.get_json()

                if 'mode' not in data:
                    return jsonify({'error': 'Mode is required'}), 400

                mode = OperatingMode(data['mode'])
                mode_config = data.get('config', {})

                # Validate and update config
                self.config_manager.update_mode_config(mode, mode_config)

                # If this is the current mode, apply changes immediately
                current_mode = self.config_manager.get_current_mode()
                if current_mode == mode:
                    config_obj = self.config_manager.get_mode_config(mode)
                    self.gpio_controller.set_mode(mode, config_obj)

                return jsonify({'success': True})

            except ValueError as e:
                return jsonify({'error': f'Invalid mode: {str(e)}'}), 400
            except ConfigValidationError as e:
                return jsonify({'error': f'Invalid configuration: {str(e)}'}), 400
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/mode', methods=['POST'])
        def set_mode():
            """Change the operating mode."""
            try:
                data = request.get_json()

                if 'mode' not in data:
                    return jsonify({'error': 'Mode is required'}), 400

                mode = OperatingMode(data['mode'])

                # Get configuration for this mode
                mode_config = self.config_manager.get_mode_config(mode)

                # Update any provided config values
                if 'config' in data:
                    config_dict = mode_config.to_dict()
                    config_dict.update(data['config'])
                    self.config_manager.update_mode_config(mode, config_dict)
                    mode_config = self.config_manager.get_mode_config(mode)

                # Save current mode
                self.config_manager.set_current_mode(mode)

                # Apply to GPIO controller
                self.gpio_controller.set_mode(mode, mode_config)

                return jsonify({'success': True, 'mode': mode.value})

            except ValueError as e:
                return jsonify({'error': f'Invalid mode: {str(e)}'}), 400
            except Exception as e:
                return jsonify({'error': str(e)}), 500

    def _setup_socketio(self):
        """Set up SocketIO event handlers."""

        @self.socketio.on('connect', namespace='/lights')
        def handle_connect():
            """Handle client connection."""
            print('Client connected')
            # Send current status to newly connected client
            status = self.gpio_controller.get_current_state()
            emit('status_update', status.to_dict())

        @self.socketio.on('disconnect', namespace='/lights')
        def handle_disconnect():
            """Handle client disconnection."""
            print('Client disconnected')

        @self.socketio.on('request_status', namespace='/lights')
        def handle_request_status():
            """Handle status request from client."""
            status = self.gpio_controller.get_current_state()
            emit('status_update', status.to_dict())

    def _on_status_change(self, status: StatusUpdate):
        """Called by GPIO controller when status changes.

        Args:
            status: New status update
        """
        # Only emit if status actually changed
        if self.last_status is None or status.to_dict() != self.last_status.to_dict():
            self.last_status = status
            self.socketio.emit('status_update', status.to_dict(), namespace='/lights')

    def start(self, host: str = '0.0.0.0', port: int = 5000, debug: bool = False):
        """Start the web server.

        Args:
            host: Host to bind to
            port: Port to listen on
            debug: Enable debug mode
        """
        # Start GPIO controller
        current_mode = self.config_manager.get_current_mode()
        mode_config = self.config_manager.get_mode_config(current_mode)
        self.gpio_controller.set_mode(current_mode, mode_config)
        self.gpio_controller.start()

        print(f"Starting web server on {host}:{port}")
        print(f"Initial mode: {current_mode.name}")

        # Run the server
        self.socketio.run(self.app, host=host, port=port, debug=debug, allow_unsafe_werkzeug=True)

    def stop(self):
        """Stop the web server and GPIO controller."""
        print("Stopping web server...")
        self.gpio_controller.stop()
