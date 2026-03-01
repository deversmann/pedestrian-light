# Pedestrian Light Controller

A web-based pedestrian crossing light controller for Raspberry Pi with real-time monitoring and configuration.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-green.svg)
![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi-red.svg)

## Features

- 🌐 **Web-based Interface** - Control and monitor lights from any browser
- 🔄 **Real-time Updates** - WebSocket-based live status display
- ⚙️ **5 Operating Modes** - Off, Hand Only, Man Only, Alternate, Full Cycle
- 💾 **Persistent Configuration** - Settings saved automatically and restored on restart
- 🧵 **Thread-safe Operation** - Concurrent web server and GPIO control
- 🎛️ **Configurable Timings** - Adjust all durations via web interface
- 🔌 **Mock GPIO Support** - Develop and test without Raspberry Pi hardware
- 🚦 **Immediate Response** - Mode changes take effect instantly

## Hardware Requirements

- Raspberry Pi (any model with GPIO)
- Pedestrian crossing light fixture with:
  - Hand signal (don't walk) - connected to GPIO Pin 6
  - Man signal (walk) - connected to GPIO Pin 22
  - Integrated countdown display (hardware-controlled, no GPIO needed)

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd pedestrian-light

# Install dependencies
pip install -r requirements.txt
```

### Development Mode (No Hardware Required)

Test the application on any computer using mock GPIO:

```bash
# Set environment variable for mock GPIO
export GPIOZERO_PIN_FACTORY=mock

# Run the application
python main.py
```

Open your browser to `http://localhost:5000`

### Production Mode (Raspberry Pi)

```bash
# Run the application
python main.py
```

Access the web interface at `http://<raspberry-pi-ip>:5000`

### Install as System Service

For automatic startup on boot:

```bash
# Copy service file
sudo cp systemd/pedestrian-light.service /etc/systemd/system/

# Update the service file if your paths differ
sudo nano /etc/systemd/system/pedestrian-light.service

# Reload systemd, enable and start service
sudo systemctl daemon-reload
sudo systemctl enable pedestrian-light.service
sudo systemctl start pedestrian-light.service

# Check status
sudo systemctl status pedestrian-light.service

# View logs
sudo journalctl -u pedestrian-light.service -f
```

## Operating Modes

### Mode 1: Off
Both lights are turned off.

### Mode 2: Hand Only
Display only the hand (don't walk) signal.
- **Steady mode**: Hand light stays on continuously
- **Blinking mode**: Hand light blinks at configurable intervals

### Mode 3: Man Only
Display only the man (walk) signal.
- **Steady mode**: Man light stays on continuously
- **Blinking mode**: Man light blinks at configurable intervals

### Mode 4: Alternate
Hand and man lights alternate.
- Configurable duration for each light
- Optional blinking for either or both lights
- Independent blink timing for hand and man

### Mode 5: Full Cycle
Complete pedestrian crossing cycle (matches original demo.py):
1. Man light (walk signal) - configurable duration (default: 15s)
2. Hand blinking (don't walk warning) - configurable duration and blink rate (default: 15s, 0.5s on/off)
3. Hand solid (don't walk) - configurable duration (default: 30s)

The integrated countdown display will automatically count down during the hand blinking phase.

## Configuration

Settings are stored in `config/settings.yaml` and can be modified via:
- Web interface (recommended)
- Direct YAML file editing
- REST API

Configuration persists across restarts.

### Example Configuration

```yaml
current_mode: 5
modes:
  mode_5:
    man_duration: 15.0
    hand_blink_duration: 15.0
    hand_solid_duration: 30.0
    blink_on: 0.5
    blink_off: 0.5
server:
  host: 0.0.0.0
  port: 5000
  debug: false
gpio:
  hand_pin: 6
  man_pin: 22
```

## Web API

### HTTP Endpoints

- `GET /` - Web interface
- `GET /api/status` - Get current system status
- `GET /api/config` - Get current configuration
- `POST /api/mode` - Change operating mode
- `POST /api/config` - Update mode configuration

### WebSocket (namespace: `/lights`)

- `status_update` (server → client) - Real-time status updates
- `request_status` (client → server) - Request current status

### API Examples

**Change to Mode 5:**
```bash
curl -X POST http://localhost:5000/api/mode \
  -H "Content-Type: application/json" \
  -d '{"mode": 5}'
```

**Update Mode 5 Configuration:**
```bash
curl -X POST http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{
    "mode": 5,
    "config": {
      "man_duration": 20.0,
      "hand_blink_duration": 10.0,
      "hand_solid_duration": 25.0
    }
  }'
```

## Architecture

### Components

- **GPIO Controller** (`app/gpio_controller.py`) - Threaded GPIO control with state machine
- **Web Server** (`app/web_server.py`) - Flask + SocketIO application
- **Config Manager** (`app/config_manager.py`) - YAML-based configuration persistence
- **Data Models** (`app/models.py`) - Enums and dataclasses for type safety

### Thread Safety

The GPIO controller runs in a dedicated thread, separate from the Flask web server. All state changes use `threading.Lock` for synchronization, and mode changes are signaled via `threading.Event` for immediate response.

### Interruptible Operations

Sleep and blink operations check for interruption every 100ms, allowing mode changes to take effect immediately without waiting for cycles to complete.

## Development

### Project Structure

```
pedestrian-light/
├── app/
│   ├── __init__.py
│   ├── gpio_controller.py      # GPIO control & state machine
│   ├── config_manager.py       # Configuration management
│   ├── web_server.py           # Flask + SocketIO server
│   └── models.py               # Data models
├── static/
│   ├── css/style.css
│   ├── js/app.js               # WebSocket client
│   └── images/                 # Light images
├── templates/
│   └── index.html              # Web interface
├── config/
│   └── settings.yaml           # Persistent configuration
├── systemd/
│   └── pedestrian-light.service
├── main.py                     # Application entry point
├── demo.py                     # Original simple version (reference)
├── requirements.txt
├── README.md
├── LICENSE
└── CLAUDE.md                   # AI assistant guidance
```

### Dependencies

- Flask 3.0.0 - Web framework
- Flask-SocketIO 5.3.5 - WebSocket support
- gpiozero 2.0.1 - GPIO control
- PyYAML 6.0.1 - Configuration parsing
- eventlet 0.35.1 - Async server

### Testing

1. **Unit Testing** - Test individual components with mocked dependencies
2. **Integration Testing** - Test component interactions
3. **Hardware Testing** - Test on Raspberry Pi with actual lights

To run with mock GPIO (no hardware):
```bash
export GPIOZERO_PIN_FACTORY=mock
python main.py
```

## Troubleshooting

### Port 5000 Already in Use

Change the port in `config/settings.yaml`:
```yaml
server:
  port: 8080
```

### GPIO Permission Denied

Add your user to the GPIO group:
```bash
sudo usermod -a -G gpio $USER
```

Then log out and back in.

### Service Won't Start

Check logs:
```bash
sudo journalctl -u pedestrian-light.service -n 50
```

Verify paths in the service file match your installation.

### WebSocket Connection Fails

- Check firewall settings
- Ensure server is running
- Verify browser supports WebSockets
- Check browser console for errors

## Safety Features

- **Graceful Shutdown** - Signal handlers (SIGINT, SIGTERM) ensure lights turn off cleanly
- **Exception Handling** - Errors are logged and don't crash the system
- **Cleanup on Exit** - `atexit` handler guarantees light shutdown even on unexpected termination

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [Flask](https://flask.palletsprojects.com/)
- GPIO control via [gpiozero](https://gpiozero.readthedocs.io/)
- Real-time updates with [Flask-SocketIO](https://flask-socketio.readthedocs.io/)

## Author

Developed for Raspberry Pi-based pedestrian crossing light control.

## Version History

- **1.0.0** (2026-02-28)
  - Initial release
  - Five operating modes
  - Web-based configuration
  - Real-time status updates
  - Systemd service support
