#!/usr/bin/env python3
"""Main entry point for the pedestrian light controller."""

import sys
import signal
import atexit
from pathlib import Path

from app.config_manager import ConfigManager
from app.web_server import WebServer


# Global server instance for signal handlers
server = None


def signal_handler(signum, frame):
    """Handle shutdown signals.

    Args:
        signum: Signal number
        frame: Current stack frame
    """
    print(f"\nReceived signal {signum}, shutting down gracefully...")
    cleanup()
    sys.exit(0)


def cleanup():
    """Clean up resources before exit."""
    global server
    if server is not None:
        server.stop()
        print("Cleanup complete")


def main():
    """Main application entry point."""
    global server

    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)   # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # systemd stop
    atexit.register(cleanup)

    # Determine config file path
    config_file = Path(__file__).parent / 'config' / 'settings.yaml'

    print("=" * 60)
    print("Pedestrian Light Controller")
    print("=" * 60)
    print(f"Config file: {config_file}")

    # Initialize components
    config_manager = ConfigManager(str(config_file))
    server_config = config_manager.get_server_config()

    # Create and start web server
    server = WebServer(config_manager)

    try:
        server.start(
            host=server_config.get('host', '0.0.0.0'),
            port=server_config.get('port', 5000),
            debug=server_config.get('debug', False)
        )
    except KeyboardInterrupt:
        print("\nShutdown requested...")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    finally:
        cleanup()


if __name__ == '__main__':
    main()
