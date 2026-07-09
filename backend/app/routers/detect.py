import os
import tempfile
import uuid
from datetime import datetime

import cv2
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks

from app.schemas import (
    FrameDetectionResponse,
    VideoJobResponse,
    VideoJobStatusResponse,
    VideoJobResult,
)
from app.services.detection import (
    detect_from_image_bytes,
    get_word_buffer,
    clear_word_buffer as _clear_buffer,
    append_words_to_buffer,
)
from app.services.image_utils import prepare_image_upload
from app.services.client import llm_client, translation_client

router = APIRouter(prefix="/detect", tags=["Detection"])

_video_jobs: dict[str, dict] = {}

ALLOWED_IMAGE_TYPES = {
    "image/jpeg", "image/jpg", "image/pjpeg", "image/png", "image/webp",
    "image/bmp", "image/gif", "image/x-png",
}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/webm", "video/quicktime", "video/x-msvideo"}
MAX_IMAGE_BYTES = 15 * 1024 * 1024
MAX_VIDEO_BYTES = 100 * 1024 * 1024


@router.post("/frame", response_model=FrameDetectionResponse)
async def detect_frame(
    file: UploadFile = File(...),
    session_id: str = Form(default=""),
):
    contents = await file.read()
    try:
        return await detect_from_image_bytes(
            contents,
            file.filename or "frame.jpg",
            file.content_type or "image/jpeg",
            session_id,
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Vision processing failed: {e}")


@router.post("/image", response_model=FrameDetectionResponse)
async def detect_image(
    file: UploadFile = File(...),
    session_id: str = Form(default=""),
):
    raw = await file.read()
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="Image too large (max 15 MB).")

    contents, content_type, filename = prepare_image_upload(
        raw,
        file.filename,
        file.content_type,
    )

    try:
        return await detect_from_image_bytes(
            contents,
            filename,
            content_type,
            session_id,
            upload_mode=True,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Image detection failed: {e}")


async def _process_video_job(
    job_id: str,
    contents: bytes,
    session_id: str,
    language: str,
) -> None:
    _video_jobs[job_id]["status"] = "processing"
    tmp_path = None

    try:
        suffix = ".mp4"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            raise ValueError("Could not read video file")

        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        sample_every = max(1, int(fps * 0.5))
        max_frames = int(fps * 120)

        words: list[str] = []
        results: list[VideoJobResult] = []
        frame_idx = 0
        processed = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % sample_every == 0 and processed < max_frames:
                ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
                if ok:
                    detection = await detect_from_image_bytes(
                        buf.tobytes(),
                        f"frame_{frame_idx}.jpg",
                        "image/jpeg",
                        session_id,
                        update_buffer=False,
                        upload_mode=True,
                    )
                    sign = detection.detected_sign
                    conf = detection.confidence or 0.0

                    if sign and sign != "UNKNOWN" and conf >= 0.55:
                        if not words or words[-1] != sign:
                            words.append(sign)

                    ts_sec = frame_idx / fps
                    timestamp = f"{int(ts_sec // 60):02d}:{int(ts_sec % 60):02d}"
                    results.append(VideoJobResult(
                        timestamp=timestamp,
                        detected_words=list(words),
                        sentence=" ".join(words),
                    ))
                processed += 1

            frame_idx += 1
            if frame_idx >= max_frames:
                break

        cap.release()

        sentence = " ".join(words)
        translated = None
        if words and language != "en":
            try:
                gen = await llm_client.post("/generate", json={"words": words, "language": "en"})
                sentence = gen.get("sentence", sentence)
                tr = await translation_client.post("/translate", json={
                    "text": sentence,
                    "source_language": "en",
                    "target_language": language,
                })
                translated = tr.get("translated")
            except Exception:
                pass
        elif words:
            try:
                gen = await llm_client.post("/generate", json={"words": words, "language": "en"})
                sentence = gen.get("sentence", sentence)
            except Exception:
                pass

        if results and sentence:
            results[-1] = VideoJobResult(
                timestamp=results[-1].timestamp,
                detected_words=words,
                sentence=sentence,
                translated=translated,
            )

        if words:
            append_words_to_buffer(session_id, words)

        _video_jobs[job_id].update({
            "status": "completed",
            "detected_words": words,
            "results": [r.model_dump() for r in results[-5:]] if results else [],
            "sentence": sentence,
            "translated": translated,
            "frames_processed": processed,
            "total_frames": total_frames,
            "completed_at": datetime.utcnow().isoformat(),
        })
    except Exception as e:
        _video_jobs[job_id].update({
            "status": "failed",
            "error_message": str(e),
        })
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.post("/video", response_model=VideoJobResponse, status_code=202)
async def detect_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session_id: str = Form(default=""),
    language: str = Form(default="en"),
):
    content_type = (file.content_type or "").lower()
    if content_type and content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video type. Use MP4, WebM, or MOV.",
        )

    contents = await file.read()
    if len(contents) > MAX_VIDEO_BYTES:
        raise HTTPException(status_code=400, detail="Video too large (max 100 MB).")
    if not contents:
        raise HTTPException(status_code=400, detail="Empty video file.")

    if not session_id:
        session_id = f"sess_{uuid.uuid4().hex[:12]}"

    job_id = f"job_{uuid.uuid4().hex[:12]}"
    _video_jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "session_id": session_id,
        "language": language,
        "filename": file.filename,
        "created_at": datetime.utcnow().isoformat(),
    }

    background_tasks.add_task(_process_video_job, job_id, contents, session_id, language)

    return VideoJobResponse(
        job_id=job_id,
        status="processing",
        estimated_duration_seconds=30,
    )


@router.get("/video/{job_id}", response_model=VideoJobStatusResponse)
async def get_video_job(job_id: str):
    job = _video_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Video job not found")

    results = None
    if job.get("results"):
        results = [VideoJobResult(**r) for r in job["results"]]

    return VideoJobStatusResponse(
        job_id=job_id,
        status=job.get("status", "unknown"),
        detected_words=job.get("detected_words"),
        sentence=job.get("sentence"),
        translated=job.get("translated"),
        results=results,
        error_message=job.get("error_message"),
        frames_processed=job.get("frames_processed"),
    )


@router.get("/buffer/{session_id}")
async def read_word_buffer(session_id: str):
    return {"session_id": session_id, "words": get_word_buffer(session_id)}


@router.delete("/buffer/{session_id}")
async def clear_word_buffer(session_id: str):
    _clear_buffer(session_id)
    return {"status": "cleared"}
