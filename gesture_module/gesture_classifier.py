"""Rule-based gesture classifier using normalized MediaPipe landmarks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import hypot
from typing import Optional, Sequence, Tuple


class Gesture(str, Enum):
    NO_HAND = "No Hand"
    UNKNOWN = "Unknown"
    OPEN_PALM = "Open Palm"
    FIST = "Fist"
    INDEX_FINGER = "Index Finger"
    PINCH = "Pinch"
    TWO_FINGERS = "Two Fingers"


@dataclass(frozen=True)
class FingerState:
    thumb_extended: bool = False
    index_extended: bool = False
    middle_extended: bool = False
    ring_extended: bool = False
    pinky_extended: bool = False

    @property
    def extended_count(self) -> int:
        return sum(
            [
                self.thumb_extended,
                self.index_extended,
                self.middle_extended,
                self.ring_extended,
                self.pinky_extended,
            ]
        )


@dataclass(frozen=True)
class GestureResult:
    gesture: Gesture
    finger_state: FingerState
    index_tip: Optional[Tuple[float, float]] = None
    scroll_point: Optional[Tuple[float, float]] = None
    pinch_distance: float = 0.0
    palm_size: float = 0.0


class GestureClassifier:
    """Classifies the five MVP gestures with simple landmark rules."""

    WRIST = 0
    THUMB_TIP = 4
    THUMB_IP = 3
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_TIP = 12
    RING_PIP = 14
    RING_TIP = 16
    PINKY_PIP = 18
    PINKY_TIP = 20

    def __init__(
        self,
        finger_margin: float = 0.015,
        pinch_threshold: float = 0.32,
    ) -> None:
        self.finger_margin = finger_margin
        self.pinch_threshold = pinch_threshold

    def classify(self, landmarks: Optional[object]) -> GestureResult:
        if landmarks is None:
            return GestureResult(Gesture.NO_HAND, FingerState())

        points = landmarks.landmark
        palm_size = max(
            self._distance(points[self.WRIST], points[self.MIDDLE_MCP]),
            1e-6,
        )

        state = FingerState(
            thumb_extended=self._is_thumb_extended(points),
            index_extended=self._is_finger_extended(
                points, self.INDEX_TIP, self.INDEX_PIP
            ),
            middle_extended=self._is_finger_extended(
                points, self.MIDDLE_TIP, self.MIDDLE_PIP
            ),
            ring_extended=self._is_finger_extended(points, self.RING_TIP, self.RING_PIP),
            pinky_extended=self._is_finger_extended(
                points, self.PINKY_TIP, self.PINKY_PIP
            ),
        )

        pinch_distance = (
            self._distance(points[self.THUMB_TIP], points[self.INDEX_TIP]) / palm_size
        )
        index_tip = self._xy(points[self.INDEX_TIP])
        scroll_point = self._midpoint(points[self.INDEX_TIP], points[self.MIDDLE_TIP])

        four_fingers_open = (
            state.index_extended
            and state.middle_extended
            and state.ring_extended
            and state.pinky_extended
        )
        no_main_fingers_open = not any(
            [
                state.index_extended,
                state.middle_extended,
                state.ring_extended,
                state.pinky_extended,
            ]
        )
        index_tip_above_mcp = (
            points[self.INDEX_TIP].y < points[self.INDEX_MCP].y - self.finger_margin
        )
        pinch_candidate = pinch_distance < self.pinch_threshold and (
            state.index_extended or index_tip_above_mcp
        )

        if four_fingers_open and pinch_distance >= self.pinch_threshold:
            gesture = Gesture.OPEN_PALM
        elif pinch_candidate:
            gesture = Gesture.PINCH
        elif no_main_fingers_open:
            gesture = Gesture.FIST
        elif (
            state.index_extended
            and state.middle_extended
            and not state.ring_extended
            and not state.pinky_extended
        ):
            gesture = Gesture.TWO_FINGERS
        elif (
            state.index_extended
            and not state.middle_extended
            and not state.ring_extended
            and not state.pinky_extended
        ):
            gesture = Gesture.INDEX_FINGER
        else:
            gesture = Gesture.UNKNOWN

        return GestureResult(
            gesture=gesture,
            finger_state=state,
            index_tip=index_tip,
            scroll_point=scroll_point,
            pinch_distance=pinch_distance,
            palm_size=palm_size,
        )

    def _is_finger_extended(
        self,
        points: Sequence[object],
        tip_index: int,
        pip_index: int,
    ) -> bool:
        tip = points[tip_index]
        pip = points[pip_index]
        wrist = points[self.WRIST]
        return (
            tip.y < pip.y - self.finger_margin
            and self._distance(wrist, tip) > self._distance(wrist, pip) * 1.03
        )

    def _is_thumb_extended(self, points: Sequence[object]) -> bool:
        thumb_tip = points[self.THUMB_TIP]
        thumb_ip = points[self.THUMB_IP]
        wrist = points[self.WRIST]
        return (
            abs(thumb_tip.x - thumb_ip.x) > 0.035
            and self._distance(wrist, thumb_tip)
            > self._distance(wrist, thumb_ip) * 1.02
        )

    @staticmethod
    def _distance(a: object, b: object) -> float:
        return hypot(a.x - b.x, a.y - b.y)

    @staticmethod
    def _xy(point: object) -> Tuple[float, float]:
        return point.x, point.y

    @staticmethod
    def _midpoint(a: object, b: object) -> Tuple[float, float]:
        return (a.x + b.x) / 2.0, (a.y + b.y) / 2.0
