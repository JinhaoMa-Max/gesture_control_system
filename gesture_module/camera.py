"""Camera input wrapper for the gesture control MVP."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

try:
    import cv2
except ImportError as exc:  # pragma: no cover - depends on local environment
    raise RuntimeError(
        "OpenCV is required. Install dependencies with: pip install -r requirements.txt"
    ) from exc


@dataclass(frozen=True)
class CameraConfig:
    device_index: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 30


class Camera:
    """Small wrapper around OpenCV VideoCapture."""

    def __init__(self, config: CameraConfig) -> None:
        self.config = config
        self._capture = cv2.VideoCapture(config.device_index)
        if not self._capture.isOpened():
            raise RuntimeError(
                f"Could not open camera device {config.device_index}. "
                "Check that the webcam is connected and not used by another app."
            )

        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, config.width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, config.height)
        self._capture.set(cv2.CAP_PROP_FPS, config.fps)

    def read(self) -> Optional[object]:
        ok, frame = self._capture.read()
        if not ok or frame is None:
            return None
        return frame

    def release(self) -> None:
        self._capture.release()

