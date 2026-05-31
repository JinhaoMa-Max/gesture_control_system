"""MediaPipe hand landmark detection."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import time
from typing import Optional
from urllib.error import URLError
from urllib.request import urlretrieve

try:
    import cv2
    import mediapipe as mp
except ImportError as exc:  # pragma: no cover - depends on local environment
    raise RuntimeError(
        "OpenCV and MediaPipe are required. Install dependencies with: "
        "pip install -r requirements.txt"
    ) from exc

DEFAULT_HAND_LANDMARKER_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/latest/hand_landmarker.task"
)

HAND_CONNECTIONS = (
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (5, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (9, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (13, 17),
    (0, 17),
    (17, 18),
    (18, 19),
    (19, 20),
)


@dataclass(frozen=True)
class LandmarkList:
    landmark: list[object]


@dataclass(frozen=True)
class HandDetection:
    landmarks: Optional[LandmarkList]
    handedness: str = "Unknown"
    confidence: float = 0.0

    @property
    def has_hand(self) -> bool:
        return self.landmarks is not None


class HandTracker:
    """Detects a single hand and exposes MediaPipe landmarks."""

    def __init__(
        self,
        max_num_hands: int = 1,
        min_detection_confidence: float = 0.7,
        min_tracking_confidence: float = 0.7,
        model_asset_path: Optional[str] = None,
    ) -> None:
        self._backend = "tasks"
        self._hands = None
        self._timestamp_ms = 0

        solutions = getattr(mp, "solutions", None)
        if solutions is not None and hasattr(solutions, "hands"):
            self._backend = "solutions"
            self._mp_hands = solutions.hands
            self._hands = self._mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=max_num_hands,
                model_complexity=1,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
            )
        else:
            self._init_tasks_backend(
                max_num_hands=max_num_hands,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
                model_asset_path=model_asset_path,
            )

    @property
    def backend(self) -> str:
        return self._backend

    def detect(self, frame_bgr: object) -> HandDetection:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        frame_rgb.flags.writeable = False

        if self._backend == "solutions":
            result = self._hands.process(frame_rgb)
            return self._from_solutions_result(result)

        self._timestamp_ms = max(
            self._timestamp_ms + 1,
            int(time.monotonic() * 1000),
        )
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        result = self._hands.detect_for_video(image, self._timestamp_ms)
        return self._from_tasks_result(result)

    def draw(self, frame_bgr: object, detection: HandDetection) -> None:
        if not detection.landmarks:
            return

        height, width = frame_bgr.shape[:2]
        points = detection.landmarks.landmark
        for start, end in HAND_CONNECTIONS:
            start_point = _to_pixel(points[start], width, height)
            end_point = _to_pixel(points[end], width, height)
            cv2.line(frame_bgr, start_point, end_point, (80, 220, 120), 2, cv2.LINE_AA)

        for point in points:
            cv2.circle(frame_bgr, _to_pixel(point, width, height), 4, (40, 80, 255), -1)

    def close(self) -> None:
        if self._hands is not None:
            self._hands.close()

    def _from_solutions_result(self, result: object) -> HandDetection:
        if not result.multi_hand_landmarks:
            return HandDetection(landmarks=None)

        landmarks = LandmarkList(landmark=list(result.multi_hand_landmarks[0].landmark))
        handedness = "Unknown"
        confidence = 0.0
        if result.multi_handedness:
            classification = result.multi_handedness[0].classification[0]
            handedness = classification.label
            confidence = classification.score

        return HandDetection(
            landmarks=landmarks,
            handedness=handedness,
            confidence=confidence,
        )

    def _from_tasks_result(self, result: object) -> HandDetection:
        if not result.hand_landmarks:
            return HandDetection(landmarks=None)

        handedness = "Unknown"
        confidence = 0.0
        if result.handedness:
            category = result.handedness[0][0]
            handedness = getattr(category, "category_name", "Unknown")
            confidence = getattr(category, "score", 0.0)

        return HandDetection(
            landmarks=LandmarkList(landmark=list(result.hand_landmarks[0])),
            handedness=handedness,
            confidence=confidence,
        )

    def _init_tasks_backend(
        self,
        max_num_hands: int,
        min_detection_confidence: float,
        min_tracking_confidence: float,
        model_asset_path: Optional[str],
    ) -> None:
        from mediapipe.tasks.python.core.base_options import BaseOptions
        from mediapipe.tasks.python.vision import (
            HandLandmarker,
            HandLandmarkerOptions,
            RunningMode,
        )

        model_path = _resolve_model_path(model_asset_path)
        model_buffer = model_path.read_bytes()
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=model_buffer),
            running_mode=RunningMode.VIDEO,
            num_hands=max_num_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._hands = HandLandmarker.create_from_options(options)


def _resolve_model_path(model_asset_path: Optional[str]) -> Path:
    if model_asset_path:
        model_path = Path(model_asset_path).expanduser()
        if not model_path.exists():
            raise RuntimeError(f"指定的 MediaPipe 手部模型不存在: {model_path}")
        return model_path

    model_path = Path(__file__).resolve().parent / "models" / "hand_landmarker.task"
    if model_path.exists() and model_path.stat().st_size > 0:
        return model_path

    model_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = model_path.with_suffix(".task.tmp")
    try:
        print(f"正在下载 MediaPipe 手部模型: {DEFAULT_HAND_LANDMARKER_URL}")
        urlretrieve(DEFAULT_HAND_LANDMARKER_URL, temp_path)
        temp_path.replace(model_path)
    except (OSError, URLError) as exc:
        temp_path.unlink(missing_ok=True)
        raise RuntimeError(
            "当前 MediaPipe 版本需要 Hand Landmarker .task 模型文件，但自动下载失败。\n"
            f"请手动下载模型到: {model_path}\n"
            f"模型地址: {DEFAULT_HAND_LANDMARKER_URL}\n"
            "也可以用 --model 参数指定已有的 hand_landmarker.task。"
        ) from exc

    return model_path


def _to_pixel(point: object, width: int, height: int) -> tuple[int, int]:
    x = int(max(0.0, min(1.0, point.x)) * (width - 1))
    y = int(max(0.0, min(1.0, point.y)) * (height - 1))
    return x, y
