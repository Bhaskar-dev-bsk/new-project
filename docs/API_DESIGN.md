# SignTalk AI — API Design

Base URL: `http://localhost:8000/api/v1`

Authentication: Bearer JWT (optional in dev mode)

---

## Health & Status

### `GET /health`
Returns service health status.

**Response 200:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "services": {
    "vision": "up",
    "recognition": "up",
    "llm": "up",
    "tts": "up",
    "translation": "up",
    "database": "up"
  }
}
```

---

## Video & Sign Detection

### `POST /detect/frame`
Process a single video frame for sign detection.

**Request:** `multipart/form-data`
- `file`: image/jpeg or image/png frame
- `session_id`: string (optional)

**Response 200:**
```json
{
  "session_id": "sess_abc123",
  "landmarks": {
    "left_hand": [[0.1, 0.2, 0.0], ...],
    "right_hand": [[0.5, 0.3, 0.0], ...]
  },
  "detected_sign": "WATER",
  "confidence": 0.94,
  "timestamp": "2026-07-02T10:30:00Z"
}
```

### `POST /detect/video`
Upload a prerecorded video for batch translation.

**Request:** `multipart/form-data`
- `file`: video/mp4 or video/webm
- `language`: string (default: "en")

**Response 202:**
```json
{
  "job_id": "job_xyz789",
  "status": "processing",
  "estimated_duration_seconds": 30
}
```

### `GET /detect/video/{job_id}`
Poll video processing job status.

**Response 200:**
```json
{
  "job_id": "job_xyz789",
  "status": "completed",
  "results": [
    {
      "timestamp": "00:00:05",
      "detected_words": ["I", "WATER", "NEED"],
      "sentence": "I need some water.",
      "translated": "मुझे पानी चाहिए।"
    }
  ]
}
```

### `WebSocket /ws/detect`
Real-time sign detection stream.

**Client → Server:**
```json
{
  "type": "frame",
  "data": "<base64-encoded-jpeg>",
  "session_id": "sess_abc123"
}
```

**Server → Client:**
```json
{
  "type": "detection",
  "detected_sign": "WATER",
  "confidence": 0.94,
  "word_buffer": ["I", "WATER", "NEED"],
  "timestamp": "2026-07-02T10:30:00Z"
}
```

---

## Sentence Generation

### `POST /sentences/generate`
Convert raw sign words into a natural sentence.

**Request:**
```json
{
  "words": ["I", "WATER", "NEED"],
  "language": "en",
  "context": "casual"
}
```

**Response 200:**
```json
{
  "raw_input": "I WATER NEED",
  "generated_sentence": "I need some water.",
  "language": "en"
}
```

---

## Translation

### `POST /translate`
Translate generated sentence to target language.

**Request:**
```json
{
  "text": "I need some water.",
  "source_language": "en",
  "target_language": "hi"
}
```

**Response 200:**
```json
{
  "original": "I need some water.",
  "translated": "मुझे पानी चाहिए।",
  "source_language": "en",
  "target_language": "hi"
}
```

**Supported languages:** `en`, `hi` (Hindi), `kn` (Kannada), `ml` (Malayalam)

---

## Text-to-Speech

### `POST /tts/speak`
Generate speech audio from text.

**Request:**
```json
{
  "text": "I need some water.",
  "language": "en",
  "engine": "gtts"
}
```

**Response 200:** `audio/mpeg` binary stream

### `GET /tts/audio/{audio_id}`
Retrieve previously generated audio.

---

## Conversation History

### `GET /history`
List conversation history with pagination.

**Query params:** `page`, `limit`, `language`, `from_date`, `to_date`

**Response 200:**
```json
{
  "items": [
    {
      "id": "hist_001",
      "timestamp": "2026-07-02T10:30:00Z",
      "detected_words": ["I", "WATER", "NEED"],
      "raw_sequence": "I WATER NEED",
      "generated_sentence": "I need some water.",
      "translated_sentence": "मुझे पानी चाहिए।",
      "language": "hi",
      "audio_url": "/api/v1/tts/audio/aud_001"
    }
  ],
  "total": 42,
  "page": 1,
  "limit": 20
}
```

### `POST /history`
Save a conversation entry.

**Request:**
```json
{
  "detected_words": ["I", "WATER", "NEED"],
  "generated_sentence": "I need some water.",
  "translated_sentence": "मुझे पानी चाहिए।",
  "language": "hi"
}
```

### `GET /history/export/pdf`
Export conversation history as PDF.

**Query params:** `from_date`, `to_date`, `language`

**Response 200:** `application/pdf` binary stream

### `DELETE /history/{id}`
Delete a history entry.

---

## Emergency Mode

### `POST /emergency/trigger`
Trigger an emergency alert from gesture sequence.

**Request:**
```json
{
  "gesture_sequence": ["HELP", "HELP", "HELP"],
  "session_id": "sess_abc123",
  "location": { "lat": 12.97, "lng": 77.59 }
}
```

**Response 200:**
```json
{
  "alert_id": "alert_001",
  "type": "general_emergency",
  "message": "Emergency alert triggered",
  "notified_contacts": ["emergency@example.com"]
}
```

### `GET /emergency/gestures`
List predefined emergency gesture sequences.

---

## Camera Management

### `GET /camera/sources`
List available camera sources.

**Response 200:**
```json
{
  "sources": [
    { "id": 0, "name": "Integrated Webcam", "type": "webcam" },
    { "id": 1, "name": "IP Camera", "type": "ip", "url": "http://192.168.1.100:8080/video" }
  ]
}
```

### `POST /camera/connect`
Connect to a camera source.

**Request:**
```json
{
  "source_id": 0,
  "type": "webcam"
}
```

**Request (IP camera):**
```json
{
  "type": "ip",
  "url": "http://192.168.1.100:8080/video"
}
```

---

## Settings

### `GET /settings`
Get current application settings.

### `PUT /settings`
Update settings (language, TTS engine, offline mode, etc.).

**Request:**
```json
{
  "default_language": "hi",
  "tts_engine": "gtts",
  "offline_mode": false,
  "emergency_mode_enabled": true
}
```

---

## Error Responses

All endpoints return consistent error format:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "words field is required",
    "details": {}
  }
}
```

| HTTP Status | Code | Description |
|-------------|------|-------------|
| 400 | VALIDATION_ERROR | Invalid request body |
| 401 | UNAUTHORIZED | Missing or invalid JWT |
| 404 | NOT_FOUND | Resource not found |
| 422 | PROCESSING_ERROR | Frame/video processing failed |
| 429 | RATE_LIMITED | Too many requests |
| 500 | INTERNAL_ERROR | Server error |
| 503 | SERVICE_UNAVAILABLE | Downstream service unavailable |
