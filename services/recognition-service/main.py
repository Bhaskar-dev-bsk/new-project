"""
ISL Sign Recognition Service.

Priority:
1. Hugging Face static Keras model (Abs6187/isl-models isl_static_model.h5)
2. Local models/isl_classifier.h5
3. Rule-based finger-count fallback
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import numpy as np
from fastapi import FastAPI
from pydantic import BaseModel

logger = logging.getLogger("recognition")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="SIGNVERSE Recognition Service", version="1.1.0")

ISL_VOCABULARY = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
    "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
    "WATER", "HELP", "DOCTOR", "FOOD", "YES", "NO", "THANK_YOU",
    "PLEASE", "SORRY", "HELLO", "GOODBYE", "NEED", "WANT", "PAIN",
    "QUICK", "POLICE", "HUNGRY", "TIRED", "CALL",
]

HF_REPO = os.getenv("HF_MODEL_ID", "Abs6187/isl-models")
HF_STATIC_FILE = os.getenv("HF_STATIC_FILE", "isl_static_model.h5")
MODELS_DIR = Path(os.getenv("MODELS_DIR", "/app/models"))
HF_CACHE_DIR = Path(os.getenv("HF_CACHE_DIR", str(MODELS_DIR / "hf")))
LOCAL_H5 = MODELS_DIR / "isl_classifier.h5"
LABELS_PATH = HF_CACHE_DIR / "labels_static.json"

_model = None
_labels: list[str] = []
_backend = "none"  # hf | local | none


class ClassifyRequest(BaseModel):
    left_hand: list[list[float]] | None = None
    right_hand: list[list[float]] | None = None


def load_labels() -> list[str]:
    if LABELS_PATH.exists():
        try:
            data = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return [str(x).strip().upper().replace(" ", "_") for x in data]
        except Exception as e:
            logger.warning("Failed reading labels: %s", e)
    # Default aligned with Abs6187 isl_static_model.h5 (35 outputs)
    return ISL_VOCABULARY[:35]


def download_hf_static_model() -> Path | None:
    HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    local = HF_CACHE_DIR / HF_STATIC_FILE
    if local.exists() and local.stat().st_size > 1000:
        return local
    try:
        from huggingface_hub import hf_hub_download

        path = hf_hub_download(
            repo_id=HF_REPO,
            filename=HF_STATIC_FILE,
            local_dir=str(HF_CACHE_DIR),
        )
        return Path(path)
    except Exception as e:
        logger.warning("HF download failed (%s): %s", HF_REPO, e)
        return local if local.exists() else None


def load_keras_model(path: Path):
    import tensorflow as tf

    return tf.keras.models.load_model(str(path), compile=False)


def load_model() -> None:
    global _model, _labels, _backend
    _labels = load_labels()

    # 1) Hugging Face static model
    hf_path = download_hf_static_model()
    if hf_path and hf_path.exists():
        try:
            _model = load_keras_model(hf_path)
            _backend = "hf"
            logger.info("Loaded HF model from %s (%s classes)", hf_path, len(_labels))
            return
        except Exception as e:
            logger.warning("HF model load failed: %s", e)

    # 2) Local project model
    if LOCAL_H5.exists():
        try:
            _model = load_keras_model(LOCAL_H5)
            _backend = "local"
            _labels = ISL_VOCABULARY
            logger.info("Loaded local model from %s", LOCAL_H5)
            return
        except Exception as e:
            logger.warning("Local model load failed: %s", e)

    _model = None
    _backend = "none"
    logger.warning("No trained model loaded — using rule-based fallback")


def landmarks_to_features_42(landmarks: list[list[float]]) -> np.ndarray:
    """MediaPipe 21 points -> 42-d (x,y) wrist-normalized vector for HF static model."""
    arr = np.array(landmarks, dtype=np.float32)
    if arr.ndim != 2 or arr.shape[0] != 21:
        raise ValueError("Expected 21 landmarks")
    xy = arr[:, :2].copy()
    wrist = xy[0]
    xy = xy - wrist
    scale = float(np.max(np.linalg.norm(xy, axis=1)))
    if scale > 1e-6:
        xy = xy / scale
    return xy.reshape(1, 42)


def normalize_landmarks_flat(landmarks: list[list[float]]) -> np.ndarray:
    """Flattened 63-d (x,y,z) features for local isl_classifier.h5."""
    arr = np.array(landmarks, dtype=np.float32)
    wrist = arr[0]
    arr = arr - wrist
    scale = np.max(np.linalg.norm(arr, axis=1))
    if scale > 0:
        arr = arr / scale
    return arr.flatten().reshape(1, -1)


def _finger_extended(arr: np.ndarray, tip: int, pip: int, mcp: int) -> bool:
    """True when fingertip is farther from wrist than the joints (extended)."""
    wrist = arr[0]
    tip_d = float(np.linalg.norm(arr[tip][:2] - wrist[:2]))
    pip_d = float(np.linalg.norm(arr[pip][:2] - wrist[:2]))
    mcp_d = float(np.linalg.norm(arr[mcp][:2] - wrist[:2]))
    return tip_d > pip_d * 1.05 and tip_d > mcp_d * 1.02


def is_phone_call_handshape(landmarks: list[list[float]]) -> bool:
    """
    ISL CALL (phone): thumb + pinky extended, index/middle/ring curled
    (classic 'Y' / phone-to-ear shape). Often misclassified as HELP.
    """
    arr = np.array(landmarks, dtype=np.float32)
    if arr.shape[0] != 21:
        return False

    thumb_ext = _finger_extended(arr, 4, 3, 2)
    index_ext = _finger_extended(arr, 8, 6, 5)
    middle_ext = _finger_extended(arr, 12, 10, 9)
    ring_ext = _finger_extended(arr, 16, 14, 13)
    pinky_ext = _finger_extended(arr, 20, 18, 17)

    # Phone: thumb + pinky out, middle three mostly in
    middle_three_curled = sum([index_ext, middle_ext, ring_ext]) <= 1
    return thumb_ext and pinky_ext and middle_three_curled


def rule_based_classify(landmarks: list[list[float]]) -> tuple[str, float]:
    if is_phone_call_handshape(landmarks):
        return "CALL", 0.82

    arr = np.array(landmarks)
    fingertips = arr[[4, 8, 12, 16, 20]]
    wrist = arr[0]
    extended = sum(1 for tip in fingertips if tip[1] < wrist[1] - 0.05)
    # Prefer communicative glosses over alphabet noise for open/wave hands
    mapping = {0: "A", 1: "D", 2: "YES", 3: "HELP", 4: "HELLO", 5: "HELLO"}
    sign = mapping.get(extended, "UNKNOWN")
    confidence = 0.55 if sign != "UNKNOWN" else 0.25
    return sign, confidence


def predict(landmarks: list[list[float]]) -> tuple[str, float]:
    # Override first: phone handshape is CALL, not HELP
    if is_phone_call_handshape(landmarks):
        return "CALL", 0.88

    if _model is None:
        return rule_based_classify(landmarks)

    try:
        if _backend == "hf":
            features = landmarks_to_features_42(landmarks)
        else:
            features = normalize_landmarks_flat(landmarks)

        prediction = _model.predict(features, verbose=0)
        probs = prediction[0]
        idx = int(np.argmax(probs))
        confidence = float(probs[idx])

        # Reject ambiguous predictions (top two classes too close)
        if len(probs) > 1:
            top_two = np.partition(probs, -2)[-2:]
            margin = float(top_two.max() - top_two.min())
            if margin < 0.12:
                return "UNKNOWN", confidence * 0.5

        if confidence < 0.45:
            return "UNKNOWN", confidence

        if idx < len(_labels):
            sign = _labels[idx]
        elif idx < len(ISL_VOCABULARY):
            sign = ISL_VOCABULARY[idx]
        else:
            sign = "UNKNOWN"

        # Model often confuses CALL (phone) with HELP / Y letter
        if sign in {"HELP", "Y", "I"} and is_phone_call_handshape(landmarks):
            return "CALL", max(confidence, 0.8)

        return sign, confidence
    except Exception as e:
        logger.warning("Model predict failed, falling back: %s", e)
        return rule_based_classify(landmarks)


@app.on_event("startup")
async def startup():
    load_model()


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "model_loaded": _model is not None,
        "backend": _backend,
        "hf_repo": HF_REPO if _backend == "hf" else None,
        "num_labels": len(_labels) if _labels else 0,
    }


@app.get("/vocabulary")
async def get_vocabulary():
    signs = _labels if _labels else ISL_VOCABULARY
    return {"signs": signs, "count": len(signs), "backend": _backend}


@app.post("/classify")
async def classify_sign(request: ClassifyRequest):
    candidates: list[tuple[str, float]] = []
    for hand in (request.right_hand, request.left_hand):
        if hand and len(hand) == 21:
            sign, confidence = predict(hand)
            if sign and sign != "UNKNOWN":
                candidates.append((sign, confidence))

    if not candidates:
        return {"sign": None, "confidence": 0.0, "message": "No valid hand landmarks"}

    sign, confidence = max(candidates, key=lambda item: item[1])
    return {
        "sign": sign,
        "confidence": confidence,
        "backend": _backend,
    }
