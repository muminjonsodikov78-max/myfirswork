import cv2
import mediapipe as mp
import numpy as np
import urllib.request
import os
import time

# HandProject: webcam hand tracking -> green neon projection
W, H = 1280, 720
OFFSET_Y = 150       # increase to move the projected hand higher
SCALE = 1.15         # size of the projected hand
MODEL_FILE = "hand_landmarker.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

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
    print("Started. F = fullscreen, ESC = exit")

    start = time.monotonic()
    with HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = camera.read()
            if not ok:
                print("Could not read webcam.")
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            timestamp_ms = int((time.monotonic() - start) * 1000)
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            output = np.zeros((H, W, 3), dtype=np.uint8)

            if result.hand_landmarks:
                hand = result.hand_landmarks[0]
                points = []
                for lm in hand:
                    x = int((0.5 + (lm.x - 0.5) * SCALE) * W)
                    y = int(lm.y * H - OFFSET_Y)
                    points.append((max(0, min(W-1, x)), max(0, min(H-1, y))))

                glow = np.zeros_like(output)
                for a, b in CONNECTIONS:
                    cv2.line(glow, points[a], points[b], (0, 255, 60), 13, cv2.LINE_AA)
                glow = cv2.GaussianBlur(glow, (0, 0), 10)
                output = cv2.addWeighted(output, 1.0, glow, 0.9, 0)

                for a, b in CONNECTIONS:
                    cv2.line(output, points[a], points[b], (0, 255, 60), 3, cv2.LINE_AA)
                for x, y in points:
                    cv2.circle(output, (x, y), 5, (120, 255, 150), -1, cv2.LINE_AA)

            cv2.imshow("HAND PROJECTOR", output)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            elif key in (ord("f"), ord("F")):
                current = cv2.getWindowProperty("HAND PROJECTOR", cv2.WND_PROP_FULLSCREEN)
                mode = cv2.WINDOW_NORMAL if current == cv2.WINDOW_FULLSCREEN else cv2.WINDOW_FULLSCREEN
                cv2.setWindowProperty("HAND PROJECTOR", cv2.WND_PROP_FULLSCREEN, mode)

    camera.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
