"""OpenCV debug visualization."""

from __future__ import annotations

from typing import Tuple

try:
    import cv2
except ImportError as exc:  # pragma: no cover - depends on local environment
    raise RuntimeError(
        "OpenCV is required. Install dependencies with: pip install -r requirements.txt"
    ) from exc

from gesture_module.command_mapper import Command, MapperState
from gesture_module.gesture_classifier import GestureResult
from gesture_module.hand_tracker import HandDetection


def draw_debug_overlay(
    frame: object,
    detection: HandDetection,
    gesture_result: GestureResult,
    mapper_state: MapperState,
    command: Command,
    fps: float,
    dry_run: bool,
) -> None:
    height, width = frame.shape[:2]
    panel_w = min(520, width - 20)
    panel_h = 190
    x0, y0 = 10, 10

    overlay = frame.copy()
    mode_color = (50, 170, 80) if mapper_state.control_mode else (60, 60, 190)
    cv2.rectangle(overlay, (x0, y0), (x0 + panel_w, y0 + panel_h), (25, 25, 25), -1)
    cv2.rectangle(overlay, (x0, y0), (x0 + panel_w, y0 + 8), mode_color, -1)
    cv2.addWeighted(overlay, 0.72, frame, 0.28, 0, frame)

    mode_text = "CONTROL" if mapper_state.control_mode else "PAUSED"
    scroll_text = "ON" if mapper_state.scroll_mode else "OFF"
    command_label = command.label if command.type.value != "None" else mapper_state.last_command
    lines = [
        f"Gesture: {gesture_result.gesture.value}",
        f"Mode: {mode_text}   Scroll: {scroll_text}   Streak: {mapper_state.gesture_streak}",
        f"Command: {command_label}",
        f"Hand: {detection.handedness} {detection.confidence:.2f}   FPS: {fps:.1f}",
        f"Click cooldown: {mapper_state.click_cooldown_remaining:.1f}s   ESC: quit",
    ]
    if dry_run:
        lines.append("Dry run: desktop actions disabled")

    for index, line in enumerate(lines):
        _draw_text(frame, line, (x0 + 16, y0 + 38 + index * 28))

    _draw_point(frame, gesture_result.index_tip, width, height, (0, 220, 255))
    if mapper_state.scroll_mode:
        _draw_point(frame, gesture_result.scroll_point, width, height, (255, 180, 40))


def _draw_text(frame: object, text: str, origin: Tuple[int, int]) -> None:
    cv2.putText(
        frame,
        text,
        origin,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        (15, 15, 15),
        4,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        text,
        origin,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        (245, 245, 245),
        1,
        cv2.LINE_AA,
    )


def _draw_point(
    frame: object,
    point: object,
    width: int,
    height: int,
    color: Tuple[int, int, int],
) -> None:
    if point is None:
        return
    x = int(max(0.0, min(1.0, point[0])) * width)
    y = int(max(0.0, min(1.0, point[1])) * height)
    cv2.circle(frame, (x, y), 9, color, -1)
    cv2.circle(frame, (x, y), 12, (20, 20, 20), 2)

