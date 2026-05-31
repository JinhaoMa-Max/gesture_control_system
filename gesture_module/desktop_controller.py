"""Desktop control commands executed through PyAutoGUI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from gesture_module.command_mapper import Command, CommandType


@dataclass(frozen=True)
class DesktopControllerSettings:
    smoothing: float = 0.25
    scroll_scale: float = 600.0
    min_scroll_steps: int = 1


class DesktopController:
    """Executes high-level commands while keeping PyAutoGUI failsafe enabled."""

    def __init__(
        self,
        settings: Optional[DesktopControllerSettings] = None,
        dry_run: bool = False,
    ) -> None:
        self.settings = settings or DesktopControllerSettings()
        self.dry_run = dry_run
        self._pyautogui = None
        self._screen_size = (1920, 1080)
        self._smoothed_point: Optional[Tuple[float, float]] = None
        self._last_scroll_point: Optional[Tuple[float, float]] = None

        if not dry_run:
            import pyautogui

            pyautogui.FAILSAFE = True
            self._pyautogui = pyautogui
            self._screen_size = pyautogui.size()

    def execute(self, command: Command) -> None:
        if command.type != CommandType.SCROLL:
            self._last_scroll_point = None

        if command.type == CommandType.MOVE_CURSOR and command.point:
            self._move_cursor(command.point)
        elif command.type == CommandType.CLICK:
            self._click()
        elif command.type == CommandType.SCROLL and command.point:
            self._scroll(command.point)

    def _move_cursor(self, point: Tuple[float, float]) -> None:
        screen_w, screen_h = self._screen_size
        target = (
            self._clamp(point[0]) * (screen_w - 1),
            self._clamp(point[1]) * (screen_h - 1),
        )
        smoothed = self._smooth(target)

        if self.dry_run:
            return

        assert self._pyautogui is not None
        self._pyautogui.moveTo(smoothed[0], smoothed[1], duration=0)

    def _click(self) -> None:
        if self.dry_run:
            return

        assert self._pyautogui is not None
        self._pyautogui.click()

    def _scroll(self, point: Tuple[float, float]) -> None:
        if self._last_scroll_point is None:
            self._last_scroll_point = point
            return

        dy = point[1] - self._last_scroll_point[1]
        steps = int(-dy * self.settings.scroll_scale)
        self._last_scroll_point = point
        if abs(steps) < self.settings.min_scroll_steps:
            return

        if self.dry_run:
            return

        assert self._pyautogui is not None
        self._pyautogui.scroll(steps)

    def _smooth(self, target: Tuple[float, float]) -> Tuple[float, float]:
        alpha = self._clamp(self.settings.smoothing)
        if self._smoothed_point is None:
            self._smoothed_point = target
        else:
            previous_x, previous_y = self._smoothed_point
            self._smoothed_point = (
                previous_x + (target[0] - previous_x) * alpha,
                previous_y + (target[1] - previous_y) * alpha,
            )
        return self._smoothed_point

    @staticmethod
    def _clamp(value: float) -> float:
        return max(0.0, min(1.0, value))

