"""Run the webcam hand gesture control MVP."""

from __future__ import annotations

import argparse
import time

try:
    import cv2
except ImportError as exc:  # pragma: no cover - depends on local environment
    raise RuntimeError(
        "OpenCV is required. Install dependencies with: pip install -r requirements.txt"
    ) from exc

from gesture_module.camera import Camera, CameraConfig
from gesture_module.command_mapper import CommandMapper
from gesture_module.debug_view import draw_debug_overlay
from gesture_module.desktop_controller import (
    DesktopController,
    DesktopControllerSettings,
)
from gesture_module.gesture_classifier import GestureClassifier
from gesture_module.hand_tracker import HandTracker

WINDOW_NAME = "Gesture Control MVP"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Webcam gesture control MVP")
    parser.add_argument("--camera", type=int, default=0, help="OpenCV camera index")
    parser.add_argument("--width", type=int, default=1280, help="Camera frame width")
    parser.add_argument("--height", type=int, default=720, help="Camera frame height")
    parser.add_argument("--fps", type=int, default=30, help="Requested camera FPS")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show recognition and commands without controlling the desktop",
    )
    parser.add_argument(
        "--no-flip",
        action="store_true",
        help="Do not mirror the webcam image",
    )
    parser.add_argument(
        "--smoothing",
        type=float,
        default=0.25,
        help="Cursor smoothing factor from 0.0 to 1.0",
    )
    parser.add_argument(
        "--scroll-scale",
        type=float,
        default=600.0,
        help="Scroll sensitivity while holding the two-finger gesture",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Path to MediaPipe hand_landmarker.task for newer MediaPipe versions",
    )
    return parser


def run(args: argparse.Namespace) -> None:
    camera = None
    tracker = None

    try:
        tracker = HandTracker(model_asset_path=args.model)
        camera = Camera(
            CameraConfig(
                device_index=args.camera,
                width=args.width,
                height=args.height,
                fps=args.fps,
            )
        )
        classifier = GestureClassifier()
        mapper = CommandMapper()
        controller = DesktopController(
            DesktopControllerSettings(
                smoothing=args.smoothing,
                scroll_scale=args.scroll_scale,
            ),
            dry_run=args.dry_run,
        )

        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
        previous_time = time.perf_counter()
        fps = 0.0

        while True:
            frame = camera.read()
            if frame is None:
                print("Camera frame read failed; exiting.")
                break

            if not args.no_flip:
                frame = cv2.flip(frame, 1)

            detection = tracker.detect(frame)
            gesture_result = classifier.classify(detection.landmarks)
            command = mapper.map(gesture_result)
            controller.execute(command)

            tracker.draw(frame, detection)

            now = time.perf_counter()
            elapsed = now - previous_time
            previous_time = now
            if elapsed > 0:
                fps = 0.9 * fps + 0.1 * (1.0 / elapsed) if fps else 1.0 / elapsed

            draw_debug_overlay(
                frame,
                detection,
                gesture_result,
                mapper.state(),
                command,
                fps,
                args.dry_run,
            )
            cv2.imshow(WINDOW_NAME, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
    finally:
        if tracker is not None:
            tracker.close()
        if camera is not None:
            camera.release()
        cv2.destroyAllWindows()


def main() -> None:
    args = build_parser().parse_args()
    run(args)


if __name__ == "__main__":
    main()
