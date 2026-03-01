"""GPIO controller for pedestrian light hardware."""

import time
import threading
from typing import Callable, Optional

from gpiozero import DigitalOutputDevice

from .models import LightState, OperatingMode, StatusUpdate, ModeConfig


class GPIOController:
    """Controls GPIO pins for pedestrian light with thread-safe operation."""

    def __init__(self, hand_pin: int = 6, man_pin: int = 22,
                 status_callback: Optional[Callable[[StatusUpdate], None]] = None):
        """Initialize GPIO controller.

        Args:
            hand_pin: GPIO pin number for hand (don't walk) light
            man_pin: GPIO pin number for man (walk) light
            status_callback: Optional callback function called on status changes
        """
        self.hand_pin = hand_pin
        self.man_pin = man_pin
        self.status_callback = status_callback

        # Initialize GPIO devices
        self.hand = DigitalOutputDevice(hand_pin)
        self.man = DigitalOutputDevice(man_pin)

        # Threading controls
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._mode_change_event = threading.Event()
        self._control_thread = None

        # State
        self._current_mode = OperatingMode.OFF
        self._current_config = ModeConfig()
        self._current_state = LightState.OFF

        print(f"GPIO Controller initialized (hand=Pin{hand_pin}, man=Pin{man_pin})")

    def start(self) -> None:
        """Start the GPIO control thread."""
        if self._control_thread is not None and self._control_thread.is_alive():
            print("GPIO controller already running")
            return

        self._stop_event.clear()
        self._control_thread = threading.Thread(target=self._control_loop, daemon=True)
        self._control_thread.start()
        print("GPIO controller started")

    def stop(self) -> None:
        """Stop the GPIO control thread and turn off all lights."""
        if self._control_thread is None:
            return

        print("Stopping GPIO controller...")
        self._stop_event.set()
        self._mode_change_event.set()  # Wake up if sleeping

        if self._control_thread.is_alive():
            self._control_thread.join(timeout=5.0)

        # Ensure lights are off
        self.hand.off()
        self.man.off()
        print("GPIO controller stopped, lights off")

    def set_mode(self, mode: OperatingMode, config: ModeConfig) -> None:
        """Change the operating mode.

        This is thread-safe and will interrupt the current mode immediately.

        Args:
            mode: New operating mode
            config: Configuration for the mode
        """
        with self._lock:
            self._current_mode = mode
            self._current_config = config
            self._mode_change_event.set()  # Signal mode change
        print(f"Mode changed to {mode.name}")

    def get_current_state(self) -> StatusUpdate:
        """Get the current status.

        Returns:
            StatusUpdate object with current state
        """
        with self._lock:
            return StatusUpdate(
                mode=self._current_mode.value,
                light_state=self._current_state.value,
                hand_active=self.hand.is_active,
                man_active=self.man.is_active,
            )

    def _control_loop(self) -> None:
        """Main control loop running in a separate thread."""
        while not self._stop_event.is_set():
            self._mode_change_event.clear()

            # Get current mode and config
            with self._lock:
                mode = self._current_mode
                config = self._current_config

            # Execute the appropriate mode
            try:
                if mode == OperatingMode.OFF:
                    self._execute_mode_1()
                elif mode == OperatingMode.HAND_ONLY:
                    self._execute_mode_2(config)
                elif mode == OperatingMode.MAN_ONLY:
                    self._execute_mode_3(config)
                elif mode == OperatingMode.ALTERNATE:
                    self._execute_mode_4(config)
                elif mode == OperatingMode.FULL_CYCLE:
                    self._execute_mode_5(config)
            except Exception as e:
                print(f"Error in control loop: {e}")
                self._interruptible_sleep(1.0)

    def _execute_mode_1(self) -> None:
        """Mode 1: Both lights off."""
        self.hand.off()
        self.man.off()
        self._update_status(LightState.OFF)

        # Wait until mode changes or stop signal
        while not self._mode_change_event.is_set() and not self._stop_event.is_set():
            time.sleep(0.1)

    def _execute_mode_2(self, config: ModeConfig) -> None:
        """Mode 2: Hand only (steady or blinking).

        Args:
            config: Mode configuration
        """
        self.man.off()

        if config.steady:
            # Steady hand light
            self.hand.on()
            self._update_status(LightState.HAND_ON)

            while not self._mode_change_event.is_set() and not self._stop_event.is_set():
                time.sleep(0.1)
        else:
            # Blinking hand light
            self._update_status(LightState.HAND_BLINKING)
            while not self._mode_change_event.is_set() and not self._stop_event.is_set():
                self.hand.on()
                if not self._interruptible_sleep(config.blink_on):
                    break
                self.hand.off()
                if not self._interruptible_sleep(config.blink_off):
                    break

        self.hand.off()

    def _execute_mode_3(self, config: ModeConfig) -> None:
        """Mode 3: Man only (steady or blinking).

        Args:
            config: Mode configuration
        """
        self.hand.off()

        if config.steady:
            # Steady man light
            self.man.on()
            self._update_status(LightState.MAN_ON)

            while not self._mode_change_event.is_set() and not self._stop_event.is_set():
                time.sleep(0.1)
        else:
            # Blinking man light
            self._update_status(LightState.MAN_ON)
            while not self._mode_change_event.is_set() and not self._stop_event.is_set():
                self.man.on()
                if not self._interruptible_sleep(config.blink_on):
                    break
                self.man.off()
                if not self._interruptible_sleep(config.blink_off):
                    break

        self.man.off()

    def _execute_mode_4(self, config: ModeConfig) -> None:
        """Mode 4: Hand and man alternate.

        Args:
            config: Mode configuration
        """
        while not self._mode_change_event.is_set() and not self._stop_event.is_set():
            # Hand phase
            self.man.off()
            if config.hand_blink:
                # Blinking hand
                self._update_status(LightState.HAND_BLINKING)
                if not self._blink(self.hand, config.hand_blink_on,
                                   config.hand_blink_off, config.hand_duration):
                    break
            else:
                # Steady hand
                self.hand.on()
                self._update_status(LightState.HAND_ON)
                if not self._interruptible_sleep(config.hand_duration):
                    break
                self.hand.off()

            if self._mode_change_event.is_set() or self._stop_event.is_set():
                break

            # Man phase
            self.hand.off()
            if config.man_blink:
                # Blinking man
                self._update_status(LightState.MAN_ON)
                if not self._blink(self.man, config.man_blink_on,
                                   config.man_blink_off, config.man_duration):
                    break
            else:
                # Steady man
                self.man.on()
                self._update_status(LightState.MAN_ON)
                if not self._interruptible_sleep(config.man_duration):
                    break
                self.man.off()

        # Clean up
        self.hand.off()
        self.man.off()

    def _execute_mode_5(self, config: ModeConfig) -> None:
        """Mode 5: Full cycle (man → hand-blink → hand-solid).

        This matches the original demo.py behavior.

        Args:
            config: Mode configuration
        """
        while not self._mode_change_event.is_set() and not self._stop_event.is_set():
            # Step 1: Man light
            self.hand.off()
            self.man.on()
            self._update_status(LightState.MAN_ON)
            if not self._interruptible_sleep(config.man_duration):
                break
            self.man.off()

            if self._mode_change_event.is_set() or self._stop_event.is_set():
                break

            # Step 2: Hand blinking
            self._update_status(LightState.HAND_BLINKING)
            if not self._blink(self.hand, config.blink_on, config.blink_off,
                               config.hand_blink_duration):
                break

            if self._mode_change_event.is_set() or self._stop_event.is_set():
                break

            # Step 3: Hand solid
            self.hand.on()
            self._update_status(LightState.HAND_ON)
            if not self._interruptible_sleep(config.hand_solid_duration):
                break
            self.hand.off()

        # Clean up
        self.hand.off()
        self.man.off()

    def _interruptible_sleep(self, duration: float) -> bool:
        """Sleep for a duration while checking for interruption signals.

        This allows mode changes and shutdown to take effect immediately.

        Args:
            duration: Time to sleep in seconds

        Returns:
            True if sleep completed normally, False if interrupted
        """
        end_time = time.time() + duration
        while time.time() < end_time:
            if self._mode_change_event.is_set() or self._stop_event.is_set():
                return False
            time.sleep(0.1)  # Check every 100ms
        return True

    def _blink(self, device: DigitalOutputDevice, on_time: float,
               off_time: float, duration: float) -> bool:
        """Blink a device for a specified duration.

        This is an interruptible alternative to gpiozero's blink() method.

        Args:
            device: The GPIO device to blink
            on_time: Time to stay on in seconds
            off_time: Time to stay off in seconds
            duration: Total duration to blink in seconds

        Returns:
            True if blink completed normally, False if interrupted
        """
        end_time = time.time() + duration

        while time.time() < end_time:
            if self._mode_change_event.is_set() or self._stop_event.is_set():
                device.off()
                return False

            device.on()
            if not self._interruptible_sleep(on_time):
                device.off()
                return False

            device.off()
            if not self._interruptible_sleep(off_time):
                return False

        return True

    def _update_status(self, state: LightState) -> None:
        """Update the current state and notify callback.

        Args:
            state: New light state
        """
        with self._lock:
            self._current_state = state

        if self.status_callback:
            status = self.get_current_state()
            try:
                self.status_callback(status)
            except Exception as e:
                print(f"Error in status callback: {e}")
