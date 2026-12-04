import cv2
import mediapipe as mp
import numpy as np
import urllib.request
import os
import time

# HandProject: webcam hand tracking -> neon finger trail
W, H = 1280, 720
OFFSET_Y = 150
SCALE = 1.15
MODEL_FILE = "hand_landmarker.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

TRAIL_SECONDS = 6.0
TRAIL_MAX_POINTS = 500

CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),
    (0,17)
]

def ensure_model():
    if not os.path.exists(MODEL_FILE):
        print("Downloading hand tracking model...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_FILE)
        print("Model downloaded.")

def main():
    ensure_model()

    BaseOptions = mp.tasks.BaseOptions
    HandLandmarker = mp.tasks.vision.HandLandmarker
    HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
    RunningMode = mp.tasks.vision.RunningMode

    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODEL_FILE),
        running_mode=RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.55,
        min_hand_presence_confidence=0.55,
        min_tracking_confidence=0.5
    )

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        raise RuntimeError("Webcam not found. Close apps using the camera and try again.")

    cv2.namedWindow("HAND PROJECTOR", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("HAND PROJECTOR", W, H)
    print("Started. F = fullscreen, C = clear trail, ESC = exit")
    print("Move your hand: the index fingertip will leave a neon trail.")

    trail = []
    start = time.monotonic()

    with HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = camera.read()
            if not ok:
                print("Could not read webcam.")
                break

            now = time.monotonic()
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            timestamp_ms = int((now - start) * 1000)
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            output = np.zeros((H, W, 3), dtype=np.uint8)

            if result.hand_landmarks:
                hand = result.hand_landmarks[0]
                points = []
                for lm in hand:
                    x = int((0.5 + (lm.x - 0.5) * SCALE) * W)
                    y = int(lm.y * H - OFFSET_Y)
                    points.append((max(0, min(W-1, x)), max(0, min(H-1, y))))

                # Always track landmark 8; do not depend on finger-pose detection.
                tip_x, tip_y = points[8]
                if not trail or trail[-1] is None:
                    trail.append((tip_x, tip_y, now))
                else:
                    last_x, last_y, _ = trail[-1]
                    if (tip_x - last_x) ** 2 + (tip_y - last_y) ** 2 >= 4:
                        trail.append((tip_x, tip_y, now))

                hand_glow = np.zeros_like(output)
                for a, b in CONNECTIONS:
                    cv2.line(hand_glow, points[a], points[b], (0, 255, 60), 13, cv2.LINE_AA)
                hand_glow = cv2.GaussianBlur(hand_glow, (0, 0), 10)
                output = cv2.addWeighted(output, 1.0, hand_glow, 0.9, 0)

                for a, b in CONNECTIONS:
                    cv2.line(output, points[a], points[b], (0, 255, 60), 3, cv2.LINE_AA)
                for x, y in points:
                    cv2.circle(output, (x, y), 5, (120, 255, 150), -1, cv2.LINE_AA)
            else:
                # Break the line so it does not connect across missing-hand frames.
                if trail and trail[-1] is not None:
                    trail.append(None)

            trail = [p for p in trail if p is None or now - p[2] <= TRAIL_SECONDS]
            if len(trail) > TRAIL_MAX_POINTS:
                trail = trail[-TRAIL_MAX_POINTS:]

            trail_glow = np.zeros_like(output)
            trail_core = np.zeros_like(output)
            previous = None

            for item in trail:
                if item is None:
                    previous = None
                    continue

                x, y, point_time = item
                age = now - point_time
                fade = max(0.0, 1.0 - age / TRAIL_SECONDS)

                if previous is not None:
                    px, py, _ = previous
                    glow_color = (int(255 * fade), int(90 * fade), int(20 * fade))
                    core_color = (int(255 * fade), int(230 * fade), int(180 * fade))
                    cv2.line(trail_glow, (px, py), (x, y), glow_color, 22, cv2.LINE_AA)
                    cv2.line(trail_core, (px, py), (x, y), core_color, 5, cv2.LINE_AA)

                # A bright dot makes the fingertip visible even when it is still.
                cv2.circle(trail_glow, (x, y), 12, (255, 100, 20), -1, cv2.LINE_AA)
                cv2.circle(trail_core, (x, y), 4, (255, 255, 220), -1, cv2.LINE_AA)
                previous = item

            trail_glow = cv2.GaussianBlur(trail_glow, (0, 0), 12)
            output = cv2.addWeighted(output, 1.0, trail_glow, 1.0, 0)
            output = cv2.addWeighted(output, 1.0, trail_core, 1.0, 0)

            cv2.imshow("HAND PROJECTOR", output)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            elif key in (ord("f"), ord("F")):
                current = cv2.getWindowProperty("HAND PROJECTOR", cv2.WND_PROP_FULLSCREEN)
                mode = cv2.WINDOW_NORMAL if current == cv2.WINDOW_FULLSCREEN else cv2.WINDOW_FULLSCREEN
                cv2.setWindowProperty("HAND PROJECTOR", cv2.WND_PROP_FULLSCREEN, mode)
            elif key in (ord("c"), ord("C")):
                trail.clear()

    camera.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
