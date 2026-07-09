from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# --- Detection ---

class LandmarkPoint(BaseModel):
    x: float
    y: float
    z: float = 0.0


class HandLandmarks(BaseModel):
    left_hand: Optional[list[list[float]]] = None
    right_hand: Optional[list[list[float]]] = None


class FrameDetectionResponse(BaseModel):
    session_id: str
    landmarks: HandLandmarks
    detected_sign: Optional[str] = None
    confidence: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    hands_detected: int = 0
    brightness: Optional[float] = None
    hint: Optional[str] = None


class VideoJobResponse(BaseModel):
    job_id: str
    status: str
    estimated_duration_seconds: Optional[int] = None


class VideoJobResult(BaseModel):
    timestamp: str
    detected_words: list[str]
    sentence: str
    translated: Optional[str] = None


class VideoJobStatusResponse(BaseModel):
    job_id: str
    status: str
    detected_words: Optional[list[str]] = None
    sentence: Optional[str] = None
    translated: Optional[str] = None
    results: Optional[list[VideoJobResult]] = None
    error_message: Optional[str] = None
    frames_processed: Optional[int] = None


# --- Sentences ---

class SentenceGenerateRequest(BaseModel):
    words: list[str]
    language: str = "en"
    context: str = "casual"


class SentenceGenerateResponse(BaseModel):
    raw_input: str
    generated_sentence: str
    language: str


# --- Voice to Sign ---

class VoiceToSignRequest(BaseModel):
    text: str
    source_language: str = "en"


class SignGloss(BaseModel):
    gloss: str
    type: str  # "word" | "letter"
    description: str


class VoiceToSignResponse(BaseModel):
    transcript: str
    glosses: list[str]
    signs: list[SignGloss]
    source_language: str


# --- Translation ---

class TranslateRequest(BaseModel):
    text: str
    source_language: str = "en"
    target_language: str = "hi"


class TranslateResponse(BaseModel):
    original: str
    translated: str
    source_language: str
    target_language: str


# --- TTS ---

class TTSRequest(BaseModel):
    text: str
    language: str = "en"
    engine: str = "gtts"


# --- History ---

class HistoryCreate(BaseModel):
    detected_words: list[str]
    generated_sentence: str
    translated_sentence: Optional[str] = None
    language: str = "en"
    session_id: Optional[str] = None
    confidence_avg: Optional[float] = None


class HistoryItem(BaseModel):
    id: str
    timestamp: datetime
    detected_words: list[str]
    raw_sequence: str
    generated_sentence: str
    translated_sentence: Optional[str] = None
    language: str
    audio_url: Optional[str] = None

    model_config = {"from_attributes": True}


class HistoryListResponse(BaseModel):
    items: list[HistoryItem]
    total: int
    page: int
    limit: int


# --- Emergency ---

class EmergencyTriggerRequest(BaseModel):
    gesture_sequence: list[str]
    session_id: Optional[str] = None
    location: Optional[dict[str, float]] = None


class EmergencyTriggerResponse(BaseModel):
    alert_id: str
    type: str
    message: str
    notified_contacts: list[str] = []


class EmergencyGesture(BaseModel):
    name: str
    gesture_sequence: list[str]
    alert_type: str
    message_template: str


# --- Camera ---

class CameraSource(BaseModel):
    id: int
    name: str
    type: str
    url: Optional[str] = None


class CameraConnectRequest(BaseModel):
    source_id: Optional[int] = None
    type: str = "webcam"
    url: Optional[str] = None


# --- Settings ---

class AppSettings(BaseModel):
    default_language: str = "en"
    tts_engine: str = "gtts"
    offline_mode: bool = False
    emergency_mode_enabled: bool = True


# --- Health ---

class ServiceHealth(BaseModel):
    vision: str = "unknown"
    recognition: str = "unknown"
    llm: str = "unknown"
    tts: str = "unknown"
    translation: str = "unknown"
    database: str = "unknown"


class HealthResponse(BaseModel):
    status: str
    version: str
    services: ServiceHealth
