import json
import base64
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["WebSocket"])

_word_buffers: dict[str, list[str]] = {}


@router.websocket("/ws/detect")
async def websocket_detect(websocket: WebSocket):
    await websocket.accept()
    session_id = f"sess_{datetime.utcnow().strftime('%H%M%S')}"

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if message.get("type") == "frame":
                session_id = message.get("session_id", session_id)
                # In production, forward frame to vision + recognition services
                # For now, acknowledge with mock detection event
                await websocket.send_json({
                    "type": "ack",
                    "session_id": session_id,
                    "timestamp": datetime.utcnow().isoformat(),
                })

            elif message.get("type") == "sign_detected":
                sign = message.get("sign", "")
                confidence = message.get("confidence", 0.0)
                buffer = _word_buffers.setdefault(session_id, [])

                if sign and (not buffer or buffer[-1] != sign):
                    buffer.append(sign)

                await websocket.send_json({
                    "type": "detection",
                    "detected_sign": sign,
                    "confidence": confidence,
                    "word_buffer": buffer,
                    "timestamp": datetime.utcnow().isoformat(),
                })

    except WebSocketDisconnect:
        pass
