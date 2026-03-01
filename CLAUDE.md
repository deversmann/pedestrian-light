# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A web-based pedestrian crossing light controller for Raspberry Pi. The system provides a Flask web interface for configuring and monitoring pedestrian crossing lights with 5 operating modes. The original [demo.py](demo.py) has been superseded by a full web application.

## Architecture

**Multi-threaded web application** with:
- Flask + Flask-SocketIO web server for HTTP and WebSocket communication
- Dedicated GPIO control thread for hardware management
- Real-time status updates via WebSockets
- YAML-based configuration persistence
- Thread-safe state management

**Key Components:**
- [app/gpio_controller.py](app/gpio_controller.py) - GPIO hardware control with threading
- [app/web_server.py](app/web_server.py) - Flask application and SocketIO integration
- [app/config_manager.py](app/config_manager.py) - Configuration persistence (YAML)
- [app/models.py](app/models.py) - Data models and enums
- [main.py](main.py) - Application entry point with signal handlers
- [static/js/app.js](static/js/app.js) - Frontend WebSocket client
- [templates/index.html](templates/index.html) - Web interface

## Development Environment

- **Python Version**: Managed via pyenv (version name: "pedestrian-light")
- **Web Framework**: Flask 3.0.0 + Flask-SocketIO 5.3.5
- **GPIO Library**: gpiozero 2.0.1
- **Configuration**: PyYAML 6.0.1
- **Async**: eventlet 0.35.1

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Or using pyenv virtual environment
pyenv virtualenv 3.11 pedestrian-light
pyenv local pedestrian-light
pip install -r requirements.txt
```

## Running the Application

### Development Mode (with Mock GPIO)

For development on non-Raspberry Pi systems, use gpiozero's built-in mock:

```bash
# Set environment variable to use mock GPIO
export GPIOZERO_PIN_FACTORY=mock

# Run the application
python main.py
```

The application will print GPIO state changes to console.

### Production Mode (Raspberry Pi)

```bash
# Run directly
python main.py

# Access web interface at http://raspberry-pi-ip:5000
```

### As a System Service

Install the systemd service for automatic startup:

```bash
# Copy service file
sudo cp systemd/pedestrian-light.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable and start service
sudo systemctl enable pedestrian-light.service
sudo systemctl start pedestrian-light.service

# Check status
sudo systemctl status pedestrian-light.service

# View logs
sudo journalctl -u pedestrian-light.service -f
```

## Hardware Configuration

- **GPIO Pin 6**: "Hand" light (don't walk signal)
- **GPIO Pin 22**: "Man" light (walk signal)

Both pins are controlled via gpiozero `DigitalOutputDevice`.

**Countdown Display**: The physical fixture has integrated circuitry that automatically counts down during hand blinking phases. No GPIO control needed for countdown - it's hardware-controlled.

## Operating Modes

The system supports 5 modes, configurable via web UI or [config/settings.yaml](config/settings.yaml):

1. **Mode 1 - Off**: Both lights off
2. **Mode 2 - Hand Only**: Hand light steady or blinking (configurable)
3. **Mode 3 - Man Only**: Man light steady or blinking (configurable)
4. **Mode 4 - Alternate**: Hand and man alternate with configurable durations and optional blinking
5. **Mode 5 - Full Cycle**: man → hand-blinking → hand-solid (matches original [demo.py](demo.py))

## Configuration

Configuration is stored in [config/settings.yaml](config/settings.yaml) and persists across restarts. The web UI provides forms for modifying all timing parameters.

**Default Mode 5 Timings** (matching original demo.py):
- Man light: 15 seconds
- Hand blinking: 15 seconds (0.5s on, 0.5s off)
- Hand solid: 30 seconds

## Web API

The application exposes REST and WebSocket APIs:

**HTTP Endpoints:**
- `GET /` - Web interface
- `GET /api/status` - Current system status
- `GET /api/config` - Current configuration
- `POST /api/mode` - Change operating mode
- `POST /api/config` - Update mode configuration

**WebSocket Events** (namespace `/lights`):
- `status_update` (emit) - Real-time status updates from server
- `request_status` (on) - Client requests current status

## Key Implementation Details

### Thread Safety

The GPIO controller runs in a dedicated thread. All state changes use `threading.Lock` for synchronization. Mode changes are signaled via `threading.Event` for immediate response.

### Interruptible Operations

Sleep and blink operations check for interruption every 100ms, allowing mode changes to take effect immediately without waiting for cycles to complete.

### Graceful Shutdown

Signal handlers (SIGINT, SIGTERM) and atexit ensure lights are always turned off on shutdown, even in case of errors.

## Development Commands

```bash
# Run with mock GPIO (development)
export GPIOZERO_PIN_FACTORY=mock
python main.py

# Run on Raspberry Pi (production)
python main.py

# Install as systemd service
sudo cp systemd/pedestrian-light.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable pedestrian-light
sudo systemctl start pedestrian-light

# View service logs
sudo journalctl -u pedestrian-light -f
```

## Testing

1. **Mock GPIO Testing**: Set `GPIOZERO_PIN_FACTORY=mock` and run `python main.py`
2. **Web Interface**: Access `http://localhost:5000` in browser
3. **Mode Switching**: Test all 5 modes via web UI, verify immediate response
4. **Configuration**: Modify timings, restart app, verify persistence
5. **WebSocket**: Open multiple browser tabs, verify real-time updates across all clients

## Project Structure

```
pedestrian-light/
├── app/
│   ├── __init__.py
│   ├── gpio_controller.py      # GPIO control & state machine (threaded)
│   ├── config_manager.py       # YAML config persistence
│   ├── web_server.py           # Flask + SocketIO
│   └── models.py               # Data models
├── static/
│   ├── css/style.css
│   ├── js/app.js               # WebSocket client
│   └── images/                 # hand-and-counter.png, man.png
├── templates/
│   └── index.html              # Web interface
├── config/
│   └── settings.yaml           # Persistent configuration
├── systemd/
│   └── pedestrian-light.service
├── main.py                     # Entry point
├── demo.py                     # Original simple version (reference)
├── requirements.txt
├── README.md
├── LICENSE                     # MIT License
└── CLAUDE.md                   # This file
```

## Current Project Status

**Version**: 1.0.0 - Initial implementation complete (2026-02-28)

**Status**: ✅ Implementation complete, awaiting testing on actual hardware

### What's Been Implemented

All core features have been implemented:
- ✅ Five operating modes with full GPIO control
- ✅ Flask web server with REST API
- ✅ Real-time WebSocket status updates
- ✅ YAML configuration persistence
- ✅ Thread-safe GPIO controller
- ✅ Responsive web interface
- ✅ Mock GPIO support for development
- ✅ Systemd service configuration
- ✅ Complete documentation (README.md, CLAUDE.md)
- ✅ MIT License

### Testing Priority

The following areas need testing on actual Raspberry Pi hardware:

1. **Hardware Integration**
   - GPIO pin control (Pin 6 = hand, Pin 22 = man)
   - Verify countdown display integrates correctly during hand blinking
   - Test all 5 modes with physical lights

2. **Mode Behavior**
   - Mode 5 should match original [demo.py](demo.py) timing
   - Mode changes should be immediate (interruptible)
   - Blinking should be smooth and accurate

3. **Web Interface**
   - Real-time status updates during mode changes
   - Configuration changes persist across restarts
   - Multiple browser clients receive synchronized updates

4. **System Service**
   - Automatic startup on boot
   - Graceful shutdown (lights turn off)
   - Logging via journalctl

### Potential Issues to Watch For

**GPIO-Related:**
- Permission errors accessing GPIO pins → add user to `gpio` group
- Pin numbering confusion (BCM vs BOARD) → we use BCM (gpiozero default)
- Hardware wiring issues → verify connections match pin assignments

**WebSocket-Related:**
- Connection drops → check firewall, ensure eventlet is installed
- Status updates not appearing → check browser console for errors
- CORS issues if accessing from different network → adjust server config

**Configuration-Related:**
- YAML syntax errors → validate with yamllint
- Invalid timing values → config manager validates ranges
- Config file permissions → ensure writable by service user

**Threading-Related:**
- Race conditions → all implemented with proper locks
- Deadlocks → tested but watch for edge cases
- Mode change delays → should be immediate (100ms check interval)

### Known Limitations

- No authentication/authorization (by design - runs on private network)
- No HTTPS support (can be added via reverse proxy if needed)
- Single-instance only (no multi-controller support)
- Configuration changes via API don't validate as strictly as UI forms

## Debugging Tips

### Enable Debug Logging

Edit [config/settings.yaml](config/settings.yaml):
```yaml
server:
  debug: true
```

### Test Without GPIO Hardware

Always test changes with mock GPIO first:
```bash
export GPIOZERO_PIN_FACTORY=mock
python main.py
```

Watch console output for GPIO state changes.

### Common Issues

**"Address already in use" error:**
- Port 5000 is taken by another service
- Change port in config/settings.yaml

**WebSocket won't connect:**
- Check browser console (F12)
- Verify Flask-SocketIO and eventlet are installed
- Try accessing from same machine first (localhost:5000)

**Lights don't turn off on shutdown:**
- Check if cleanup() is being called (should print "Cleanup complete")
- Verify signal handlers are registered
- Test with Ctrl+C and `systemctl stop`

**Configuration changes don't persist:**
- Check file permissions on config/settings.yaml
- Verify config directory is writable
- Look for error messages in logs

## Making Changes

### Adding a New Mode

1. Add enum value to `OperatingMode` in [app/models.py](app/models.py)
2. Add mode configuration fields to `ModeConfig`
3. Implement `_execute_mode_N()` in [app/gpio_controller.py](app/gpio_controller.py)
4. Add default config to `ConfigManager.DEFAULT_CONFIG`
5. Create HTML template in [templates/index.html](templates/index.html)
6. Add mode description to [static/js/app.js](static/js/app.js)

### Modifying Timing Behavior

All timing logic is in [app/gpio_controller.py](app/gpio_controller.py):
- `_interruptible_sleep()` - adjusts sleep check interval
- `_blink()` - controls blinking behavior
- `_execute_mode_X()` - mode-specific sequences

### Changing GPIO Pins

Update pin numbers in [config/settings.yaml](config/settings.yaml):
```yaml
gpio:
  hand_pin: 6   # Change as needed
  man_pin: 22   # Change as needed
```

## Next Steps for Future Development

Potential enhancements (not currently implemented):

- **Scheduling**: Automatic mode changes based on time of day
- **Remote Control**: API authentication and HTTPS for internet access
- **Logging**: Historical logs of mode changes and uptime
- **Monitoring**: Health checks and alerting
- **UI Improvements**: Dark mode, mobile app wrapper
- **Multi-language**: Internationalization support
- **Statistics**: Usage analytics and reporting
