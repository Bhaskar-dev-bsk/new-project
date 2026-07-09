import io
import numpy as np
from fastapi import FastAPI, UploadFile, File, Query
from PIL import Image, ImageEnhance
import mediapipe as mp
import cv2

app = FastAPI(title="SIGNVERSE Vision Service", version="1.2.0")

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=True,
    max_num_hands=2,
    min_detection_confidence=0.35,
    min_tracking_confidence=0.3,
)


def extract_landmarks(hand_landmarks) -> list[list[float]]:
    return [
        [lm.x, lm.y, lm.z]
        for lm in hand_landmarks.landmark
    ]


def enhance_for_detection(rgb: np.ndarray) -> np.ndarray:
    """Brighten dark frames and boost contrast so MediaPipe can find hands."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    luma, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    luma = clahe.apply(luma)
    enhanced = cv2.cvtColor(cv2.merge([luma, a, b]), cv2.COLOR_LAB2RGB)

    mean_luma = float(np.mean(cv2.cvtColor(enhanced, cv2.COLOR_RGB2GRAY)))
    if mean_luma < 70:
        pil = Image.fromarray(enhanced)
        pil = ImageEnhance.Brightness(pil).enhance(1.6)
        pil = ImageEnhance.Contrast(pil).enhance(1.35)
        enhanced = np.array(pil)
    elif mean_luma < 110:
        pil = Image.fromarray(enhanced)
        pil = ImageEnhance.Brightness(pil).enhance(1.25)
        pil = ImageEnhance.Contrast(pil).enhance(1.15)
        enhanced = np.array(pil)

    return enhanced


def is_likely_graphic_image(rgb: np.ndarray) -> bool:
    """Detect flat illustrations/icons — MediaPipe needs real hand photos."""
    small = cv2.resize(rgb, (160, 160), interpolation=cv2.INTER_AREA)
    pixels = small.reshape(-1, 3)
    quantized = (pixels // 24) * 24
    unique_colors = len(np.unique(quantized, axis=0))

    _, counts = np.unique(quantized, axis=0, return_counts=True)
    top_n = min(5, len(counts))
    dominance = float(np.sort(counts)[-top_n:].sum()) / len(pixels)

    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    lower = np.array([0, 20, 50], dtype=np.uint8)
    upper = np.array([25, 180, 255], dtype=np.uint8)
    lower2 = np.array([160, 20, 50], dtype=np.uint8)
    upper2 = np.array([180, 180, 255], dtype=np.uint8)
    skin_mask = cv2.inRange(hsv, lower, upper) | cv2.inRange(hsv, lower2, upper2)
    skin_ratio = float(np.count_nonzero(skin_mask)) / skin_mask.size

    if unique_colors <= 20:
        return True
    if dominance >= 0.82 and skin_ratio < 0.05:
        return True
    if unique_colors <= 40 and skin_ratio < 0.03:
        return True
    return False


def _detect_with_confidence(rgb: np.ndarray, min_conf: float) -> tuple[list | None, list | None, int]:
    detector = mp_hands.Hands(
        static_image_mode=True,
        max_num_hands=2,
        min_detection_confidence=min_conf,
        min_tracking_confidence=0.3,
    )
    try:
        results = detector.process(rgb)
        left_hand = None
        right_hand = None
        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_lm, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                label = handedness.classification[0].label
                landmarks = extract_landmarks(hand_lm)
                if label == "Left":
                    left_hand = landmarks
                else:
                    right_hand = landmarks
        count = int(left_hand is not None) + int(right_hand is not None)
        return left_hand, right_hand, count
    finally:
        detector.close()


def detect_hands(rgb: np.ndarray, *, upload_mode: bool = False) -> tuple[list | None, list | None, int]:
    frame = enhance_for_detection(rgb)
    results = hands.process(frame)

    left_hand = None
    right_hand = None
    if results.multi_hand_landmarks and results.multi_handedness:
        for hand_lm, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
            label = handedness.classification[0].label
            landmarks = extract_landmarks(hand_lm)
            if label == "Left":
                left_hand = landmarks
            else:
                right_hand = landmarks

    count = int(left_hand is not None) + int(right_hand is not None)

    if count == 0 and upload_mode:
        h, w = frame.shape[:2]
        upscaled = cv2.resize(frame, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
        for candidate in (frame, upscaled):
            for conf in (0.25, 0.15):
                left_hand, right_hand, count = _detect_with_confidence(candidate, conf)
                if count > 0:
                    return left_hand, right_hand, count

    return left_hand, right_hand, count


def build_hint(hands_detected: int, mean_luma: float, graphic: bool) -> str | None:
    if hands_detected > 0:
        return None
    if graphic:
        return (
            "This looks like a graphic or sign icon. Upload a photo of a real hand "
            "against a plain background, or use the Live camera."
        )
    if mean_luma < 55:
        return "Too dark — add light facing you"
    return "No hand found — use a clear photo of your real hand (not clipart/icons)"


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/landmarks")
async def detect_landmarks(
    file: UploadFile = File(...),
    upload_mode: bool = Query(default=False),
):
    contents = await file.read()
    image = Image.open(io.BytesIO(contents)).convert("RGB")
    frame = np.array(image)

    graphic = is_likely_graphic_image(frame)
    left_hand, right_hand, hands_detected = detect_hands(frame, upload_mode=upload_mode)
    mean_luma = float(np.mean(cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)))

    return {
        "left_hand": left_hand,
        "right_hand": right_hand,
        "hands_detected": hands_detected,
        "brightness": round(mean_luma, 1),
        "is_graphic": graphic,
        "hint": build_hint(hands_detected, mean_luma, graphic),
    }


@app.post("/capture")
async def capture_frame(source_id: int = 0):
    cap = cv2.VideoCapture(source_id)
    ret, frame = cap.read()
    cap.release()

    if not ret:
        return {"error": "Failed to capture frame"}

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    left_hand, right_hand, hands_detected = detect_hands(rgb)
    return {
        "left_hand": left_hand,
        "right_hand": right_hand,
        "hands_detected": hands_detected,
    }
