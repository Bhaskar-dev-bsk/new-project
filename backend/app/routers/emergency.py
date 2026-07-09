import uuid

from fastapi import APIRouter, HTTPException
from app.config import get_settings
from app.schemas import (
    EmergencyTriggerRequest, EmergencyTriggerResponse, EmergencyGesture,
    CameraSource, CameraConnectRequest, AppSettings,
)

router = APIRouter(tags=["Emergency & Settings"])
settings = get_settings()

EMERGENCY_GESTURES = [
    EmergencyGesture(
        name="General Emergency",
        gesture_sequence=["HELP", "HELP", "HELP"],
        alert_type="general_emergency",
        message_template="Emergency alert: User needs immediate help",
    ),
    EmergencyGesture(
        name="Medical Emergency",
        gesture_sequence=["DOCTOR", "QUICK"],
        alert_type="medical_emergency",
        message_template="Medical emergency: User needs a doctor immediately",
    ),
    EmergencyGesture(
        name="Security Alert",
        gesture_sequence=["POLICE", "HELP"],
        alert_type="security_alert",
        message_template="Security alert: User needs police assistance",
    ),
]


@router.post("/emergency/trigger", response_model=EmergencyTriggerResponse)
async def trigger_emergency(request: EmergencyTriggerRequest):
    if not settings.emergency_mode_enabled:
        raise HTTPException(status_code=403, detail="Emergency mode is disabled")

    matched = None
    for gesture in EMERGENCY_GESTURES:
        if request.gesture_sequence == gesture.gesture_sequence:
            matched = gesture
            break

    if not matched:
        raise HTTPException(status_code=400, detail="Unrecognized emergency gesture sequence")

    alert_id = f"alert_{uuid.uuid4().hex[:8]}"
    return EmergencyTriggerResponse(
        alert_id=alert_id,
        type=matched.alert_type,
        message=matched.message_template,
        notified_contacts=["emergency@example.com"],
    )


@router.get("/emergency/gestures", response_model=list[EmergencyGesture])
async def list_emergency_gestures():
    return EMERGENCY_GESTURES


@router.get("/camera/sources")
async def list_camera_sources():
    return {
        "sources": [
            CameraSource(id=0, name="Integrated Webcam", type="webcam"),
            CameraSource(id=1, name="External Webcam", type="webcam"),
        ]
    }


@router.post("/camera/connect")
async def connect_camera(request: CameraConnectRequest):
    if request.type == "ip" and not request.url:
        raise HTTPException(status_code=400, detail="URL required for IP camera")

    return {
        "status": "connected",
        "source_id": request.source_id or 0,
        "type": request.type,
        "url": request.url,
    }


_app_settings = AppSettings()


@router.get("/settings", response_model=AppSettings)
async def get_settings_endpoint():
    return _app_settings


@router.put("/settings", response_model=AppSettings)
async def update_settings_endpoint(new_settings: AppSettings):
    global _app_settings
    _app_settings = new_settings
    return _app_settings
