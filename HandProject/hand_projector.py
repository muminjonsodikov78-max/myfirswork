import cv2
import mediapipe as mp
import numpy as np
import urllib.request
import os
import time
import math
from pathlib import Path

# HandProject: glowing wireframe hand + forearm for projector
W, H = 1280, 720
OFFSET_Y = 100
SCALE = 1.15

# Keep model files beside this script, regardless of the PowerShell working directory.
PROJECT_DIR = Path(__file__).resolve().parent
HAND_MODEL = PROJECT_DIR / "hand_landmarker.task"
HAND_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
POSE_MODEL = PROJECT_DIR / "pose_landmarker_lite.task"
POSE_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"

HAND_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),
    (0,17)
]

def ensure_model(filename, url):
    filename = Path(filename)
    # Re-download missing or suspiciously small/partial model files.
    if filename.exists() and filename.stat().st_size > 100_000:
        return

    if filename.exists():
        filename.unlink()

    print(f"Downloading {filename.name} ...")
    temporary_file = filename.with_suffix(filename.suffix + ".download")
    try:
        request = urllib.request.Request(
            url, headers={"User-Agent": "HandProject/1.0"}
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            with open(temporary_file, "wb") as output_file:
                output_file.write(response.read())

        if temporary_file.stat().st_size <= 100_000:
            raise RuntimeError(f"Downloaded model is too small: {filename.name}")

        temporary_file.replace(filename)
        print(f"{filename.name} downloaded successfully.")
    except Exception as exc:
        if temporary_file.exists():
            temporary_file.unlink()
        raise RuntimeError(
            f"Could not download {filename.name}. Check internet connection "
            f"and try again. Details: {exc}"
        ) from exc

def screen_point(lm):
    x = int((0.5 + (lm.x - 0.5) * SCALE) * W)
    y = int(lm.y * H - OFFSET_Y)
    return (max(0, min(W - 1, x)), max(0, min(H - 1, y)))

def draw_glow_line(layer, p1, p2, color=(0, 255, 90), thickness=2):
    cv2.line(layer, p1, p2, color, thickness, cv2.LINE_AA)

def draw_wire_forearm(glow, core, elbow, wrist):
    """Draw a tapered diamond wire mesh between elbow and wrist."""
    ex, ey = elbow
    wx, wy = wrist
    dx, dy = wx - ex, wy - ey
    length = math.hypot(dx, dy)
    if length < 35:
        return

    # Perpendicular direction and tapered forearm width.
    px, py = -dy / length, dx / length
    half_start = max(13.0, min(48.0, length * 0.19))
    half_end = max(9.0, min(34.0, length * 0.115))

    def center(t):
        return (ex + dx * t, ey + dy * t)

    def width(t):
        return half_start * (1.0 - t) + half_end * t

    # Mesh boundary.
    left = []
    right = []
    for i in range(25):
        t = i / 24.0
        cx, cy = center(t)
        w = width(t)
        left.append((int(cx + px * w), int(cy + py * w)))
        right.append((int(cx - px * w), int(cy - py * w)))
    polygon = np.array(left + right[::-1], dtype=np.int32)
    mask = np.zeros((H, W), dtype=np.uint8)
    cv2.fillPoly(mask, [polygon], 255)

    mesh = np.zeros_like(glow)

    # Longitudinal strands.
    for strand in np.linspace(-1.0, 1.0, 13):
        pts = []
        for i in range(41):
            t = i / 40.0
            cx, cy = center(t)
            w = width(t) * strand
            # Slight alternating wave gives a woven-wire appearance.
            wave = math.sin(t * math.pi * 8 + strand * 3.0) * 2.0
            pts.append((int(cx + px * (w + wave)), int(cy + py * (w + wave))))
        cv2.polylines(mesh, [np.array(pts, dtype=np.int32)], False, (0, 190, 70), 1, cv2.LINE_AA)

    # Diagonal cross strands create a diamond net.
    steps = max(8, int(length / 12))
    for i in range(-2, steps + 3):
        t0 = i / steps
        p_a = []
        p_b = []
        for j in range(13):
            s = j / 12.0
            t = t0 + (s - 0.5) * 0.13
            if 0.0 <= t <= 1.0:
                cx, cy = center(t)
                offset = (s * 2.0 - 1.0) * width(t)
                p_a.append((int(cx + px * offset), int(cy + py * offset)))
        for j in range(13):
            s = j / 12.0
            t = t0 + (0.5 - s) * 0.13
            if 0.0 <= t <= 1.0:
                cx, cy = center(t)
                offset = (s * 2.0 - 1.0) * width(t)
                p_b.append((int(cx + px * offset), int(cy + py * offset)))
        if len(p_a) > 1:
            cv2.polylines(mesh, [np.array(p_a, dtype=np.int32)], False, (0, 220, 95), 1, cv2.LINE_AA)
        if len(p_b) > 1:
            cv2.polylines(mesh, [np.array(p_b, dtype=np.int32)], False, (0, 220, 95), 1, cv2.LINE_AA)

    mesh = cv2.bitwise_and(mesh, mesh, mask=mask)
    glow[:] = cv2.addWeighted(glow, 1.0, mesh, 1.0, 0)
    # Strong outer silhouette and wrist/elbow rings.
    cv2.polylines(glow, [polygon], True, (0, 255, 100), 2, cv2.LINE_AA)
    for t in (0.0, 0.18, 0.36, 0.54, 0.72, 0.90, 1.0):
        cx, cy = center(t)
        w = width(t)
        a = (int(cx + px * w), int(cy + py * w))
        b = (int(cx - px * w), int(cy - py * w))
        draw_glow_line(glow, a, b, (0, 200, 80), 1)

def draw_wire_hand(glow, core, points):
    # Main finger and palm skeleton.
    for a, b in HAND_CONNECTIONS:
        draw_glow_line(glow, points[a], points[b], (0, 255, 90), 2)
        draw_glow_line(core, points[a], points[b], (120, 255, 170), 1)

    # Extra palm diagonals form a small triangular wire net.
    palm = [0, 5, 9, 13, 17]
    for i in range(len(palm)):
        for j in range(i + 2, len(palm)):
            a, b = palm[i], palm[j]
            draw_glow_line(glow, points[a], points[b], (0, 180, 70), 1)

    # Fine parallel strands along each finger segment.
    for a, b in HAND_CONNECTIONS:
        ax, ay = points[a]
        bx, by = points[b]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        if length < 5:
            continue
        px, py = -dy / length, dx / length
        for offset in (-3, 3):
            p1 = (int(ax + px * offset), int(ay + py * offset))
            p2 = (int(bx + px * offset), int(by + py * offset))
            draw_glow_line(glow, p1, p2, (0, 190, 80), 1)

    for x, y in points:
        cv2.circle(glow, (x, y), 4, (0, 255, 100), -1, cv2.LINE_AA)
        cv2.circle(core, (x, y), 2, (170, 255, 190), -1, cv2.LINE_AA)

def main():
    ensure_model(HAND_MODEL, HAND_MODEL_URL)
    ensure_model(POSE_MODEL, POSE_MODEL_URL)

    BaseOptions = mp.tasks.BaseOptions
    RunningMode = mp.tasks.vision.RunningMode

    hand_options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=HAND_MODEL),
        running_mode=RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5
    )
    pose_options = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=POSE_MODEL),
        running_mode=RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.45,
        min_pose_presence_confidence=0.45,
        min_tracking_confidence=0.45
    )

    # Try common Windows camera backends in order.
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        camera.release()
        camera = cv2.VideoCapture(0, cv2.CAP_MSMF)
    if not camera.isOpened():
        camera.release()
        camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        camera.release()
        raise RuntimeError(
            "Webcam could not be opened. Close Camera/Zoom/Teams/browser tabs "
            "that may be using it, then run the program again."
        )

    cv2.namedWindow("HAND PROJECTOR", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("HAND PROJECTOR", W, H)
    print("Wireframe hand + forearm projector started.")
    print("Keep your hand and lower arm visible to the camera.")
    print("F = fullscreen, ESC = exit")

    start = time.monotonic()
    with mp.tasks.vision.HandLandmarker.create_from_options(hand_options) as hand_tracker, \
         mp.tasks.vision.PoseLandmarker.create_from_options(pose_options) as pose_tracker:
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

            hand_result = hand_tracker.detect_for_video(mp_image, timestamp_ms)
            pose_result = pose_tracker.detect_for_video(mp_image, timestamp_ms)

            glow = np.zeros((H, W, 3), dtype=np.uint8)
            core = np.zeros_like(glow)

            if hand_result.hand_landmarks:
                hand = hand_result.hand_landmarks[0]
                points = [screen_point(lm) for lm in hand]
                wrist = points[0]

                # Use the pose model ONLY to find the elbow.
                # The forearm must end at hand landmark 0 (the real detected wrist),
                # not at the pose model's approximate wrist point.
                if pose_result.pose_landmarks:
                    pose = pose_result.pose_landmarks[0]
                    candidates = [
                        (pose[13], pose[15]),  # left elbow, left pose wrist
                        (pose[14], pose[16])   # right elbow, right pose wrist
                    ]
                    best_elbow = None
                    best_score = float("inf")

                    for elbow_lm, pose_wrist_lm in candidates:
                        elbow_visibility = getattr(elbow_lm, "visibility", 1.0)
                        if elbow_visibility < 0.25:
                            continue

                        elbow_pt = screen_point(elbow_lm)
                        dx = wrist[0] - elbow_pt[0]
                        dy = wrist[1] - elbow_pt[1]
                        arm_length = math.hypot(dx, dy)

                        # Reject implausibly short or long elbow-to-hand connections.
                        if arm_length < 35 or arm_length > W * 0.65:
                            continue

                        pose_wrist_visibility = getattr(pose_wrist_lm, "visibility", 0.0)
                        if pose_wrist_visibility >= 0.25:
                            pose_wrist_pt = screen_point(pose_wrist_lm)
                            score = ((pose_wrist_pt[0] - wrist[0]) ** 2 +
                                     (pose_wrist_pt[1] - wrist[1]) ** 2)
                        else:
                            # If the pose wrist is uncertain, still use the visible elbow
                            # and connect it directly to the hand model's wrist.
                            score = arm_length ** 2

                        if score < best_score:
                            best_score = score
                            best_elbow = elbow_pt

                    if best_elbow is not None:
                        draw_wire_forearm(glow, core, best_elbow, wrist)

                draw_wire_hand(glow, core, points)

            # Soft neon halo with a crisp wireframe on top.
            halo = cv2.GaussianBlur(glow, (0, 0), 9)
            output = cv2.addWeighted(halo, 0.75, glow, 1.0, 0)
            output = cv2.addWeighted(output, 1.0, core, 1.0, 0)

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
