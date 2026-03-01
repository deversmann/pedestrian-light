"""Data models for the pedestrian light controller."""

from enum import Enum
from dataclasses import dataclass, asdict
from typing import Optional
import time


class LightState(Enum):
    """Represents the current state of the lights."""
    OFF = "off"
    HAND_ON = "hand_on"
    HAND_BLINKING = "hand_blinking"
    MAN_ON = "man_on"


class OperatingMode(Enum):
    """The five operating modes of the system."""
    OFF = 1
    HAND_ONLY = 2
    MAN_ONLY = 3
    ALTERNATE = 4
    FULL_CYCLE = 5


@dataclass
class StatusUpdate:
    """Represents the current status of the system for web clients."""
    mode: int
    light_state: str
    hand_active: bool
    man_active: bool
    timestamp: float = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()

    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class ModeConfig:
    """Configuration for a specific operating mode."""
    # Mode 2 & 3: Hand/Man only
    steady: Optional[bool] = True
    blink_on: Optional[float] = 0.5
    blink_off: Optional[float] = 0.5

    # Mode 4: Alternate
    hand_duration: Optional[float] = 30.0
    man_duration: Optional[float] = 15.0
    hand_blink: Optional[bool] = False
    man_blink: Optional[bool] = False
    hand_blink_on: Optional[float] = 0.5
    hand_blink_off: Optional[float] = 0.5
    man_blink_on: Optional[float] = 0.5
    man_blink_off: Optional[float] = 0.5

    # Mode 5: Full cycle
    man_duration: Optional[float] = 15.0
    hand_blink_duration: Optional[float] = 15.0
    hand_solid_duration: Optional[float] = 30.0

    def to_dict(self):
        """Convert to dictionary for YAML/JSON serialization."""
        return {k: v for k, v in asdict(self).items() if v is not None}
