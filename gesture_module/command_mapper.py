"""Gesture-to-command mapping with safety state."""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple

from gesture_module.gesture_classifier import Gesture, GestureResult


class CommandType(str, Enum):
    NONE = "None"
    ACTIVATE = "Activate"
    DEACTIVATE = "Deactivate"
    MOVE_CURSOR = "Move Cursor"
    CLICK = "Click"
    SCROLL = "Scroll"


@dataclass(frozen=True)
class Command:
    type: CommandType
    label: str = "None"
    point: Optional[Tuple[float, float]] = None


@dataclass(frozen=True)
class MapperSettings:
    activation_frames: int = 8
    deactivation_frames: int = 5
    click_frames: int = 3
    scroll_frames: int = 3
    click_cooldown_seconds: float = 0.8
    command_display_seconds: float = 1.2


@dataclass(frozen=True)
class MapperState:
    control_mode: bool
    scroll_mode: bool
    gesture_streak: int
    last_command: str
    click_cooldown_remaining: float


class CommandMapper:
    """Turns stable gestures into desktop commands."""

    def __init__(self, settings: Optional[MapperSettings] = None) -> None:
        self.settings = settings or MapperSettings()
        self.control_mode = False
        self.scroll_mode = False
        self._last_gesture = Gesture.NO_HAND
        self._gesture_streak = 0
        self._pinch_armed = True
        self._last_click_time = 0.0
        self._last_command = "None"
        self._last_command_time = 0.0

    def map(self, result: GestureResult) -> Command:
        now = time.monotonic()
        self._update_streak(result.gesture)
        if result.gesture != Gesture.PINCH:
            self._pinch_armed = True

        command = Command(CommandType.NONE)

        if self._confirmed(result.gesture, Gesture.OPEN_PALM, self.settings.activation_frames):
            if not self.control_mode:
                self.control_mode = True
                self.scroll_mode = False
                command = Command(CommandType.ACTIVATE, "Control mode on")
        elif self._confirmed(
            result.gesture, Gesture.FIST, self.settings.deactivation_frames
        ):
            if self.control_mode or self.scroll_mode:
                self.control_mode = False
                self.scroll_mode = False
                command = Command(CommandType.DEACTIVATE, "Control mode off")
        elif self.control_mode:
            command = self._map_control_command(result, now)

        if result.gesture in {Gesture.NO_HAND, Gesture.UNKNOWN, Gesture.FIST}:
            self.scroll_mode = False

        if command.type != CommandType.NONE:
            self._remember_command(command.label, now)

        return command

    def state(self) -> MapperState:
        now = time.monotonic()
        cooldown_remaining = max(
            0.0,
            self.settings.click_cooldown_seconds - (now - self._last_click_time),
        )
        last_command = self._last_command
        if now - self._last_command_time > self.settings.command_display_seconds:
            last_command = "None"

        return MapperState(
            control_mode=self.control_mode,
            scroll_mode=self.scroll_mode,
            gesture_streak=self._gesture_streak,
            last_command=last_command,
            click_cooldown_remaining=cooldown_remaining,
        )

    def _map_control_command(self, result: GestureResult, now: float) -> Command:
        if result.gesture == Gesture.INDEX_FINGER and result.index_tip:
            self.scroll_mode = False
            return Command(CommandType.MOVE_CURSOR, "Move cursor", result.index_tip)

        if result.gesture == Gesture.PINCH:
            self.scroll_mode = False
            cooldown_done = (
                now - self._last_click_time >= self.settings.click_cooldown_seconds
            )
            if (
                self._gesture_streak >= self.settings.click_frames
                and cooldown_done
                and self._pinch_armed
                and result.index_tip
            ):
                self._last_click_time = now
                self._pinch_armed = False
                return Command(CommandType.CLICK, "Single click", result.index_tip)

        if result.gesture == Gesture.TWO_FINGERS and result.scroll_point:
            if self._gesture_streak >= self.settings.scroll_frames:
                self.scroll_mode = True
                return Command(CommandType.SCROLL, "Scroll", result.scroll_point)

        return Command(CommandType.NONE)

    def _update_streak(self, gesture: Gesture) -> None:
        if gesture == self._last_gesture:
            self._gesture_streak += 1
        else:
            self._last_gesture = gesture
            self._gesture_streak = 1

    def _confirmed(self, actual: Gesture, expected: Gesture, frames: int) -> bool:
        return actual == expected and self._gesture_streak >= frames

    def _remember_command(self, label: str, now: float) -> None:
        self._last_command = label
        self._last_command_time = now
