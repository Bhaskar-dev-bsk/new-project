import io
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import ConversationHistory
from app.schemas import HistoryCreate, HistoryItem, HistoryListResponse

router = APIRouter(prefix="/history", tags=["History"])


@router.get("", response_model=HistoryListResponse)
async def list_history(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    language: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(ConversationHistory)
    count_query = select(func.count(ConversationHistory.id))

    if language:
        query = query.where(ConversationHistory.language == language)
        count_query = count_query.where(ConversationHistory.language == language)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * limit
    query = query.order_by(ConversationHistory.timestamp.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    rows = result.scalars().all()

    items = [
        HistoryItem(
            id=str(row.id),
            timestamp=row.timestamp,
            detected_words=row.detected_words,
            raw_sequence=row.raw_sequence,
            generated_sentence=row.generated_sentence,
            translated_sentence=row.translated_sentence,
            language=row.language,
            audio_url=f"/api/v1/tts/audio/{row.id}" if row.audio_file_path else None,
        )
        for row in rows
    ]

    return HistoryListResponse(items=items, total=total, page=page, limit=limit)


@router.post("", response_model=HistoryItem)
async def create_history(entry: HistoryCreate, db: AsyncSession = Depends(get_db)):
    record = ConversationHistory(
        detected_words=entry.detected_words,
        raw_sequence=" ".join(entry.detected_words),
        generated_sentence=entry.generated_sentence,
        translated_sentence=entry.translated_sentence,
        language=entry.language,
        confidence_avg=entry.confidence_avg,
        session_id=UUID(entry.session_id) if entry.session_id else None,
    )
    db.add(record)
    await db.flush()

    return HistoryItem(
        id=str(record.id),
        timestamp=record.timestamp,
        detected_words=record.detected_words,
        raw_sequence=record.raw_sequence,
        generated_sentence=record.generated_sentence,
        translated_sentence=record.translated_sentence,
        language=record.language,
    )


@router.delete("/{history_id}")
async def delete_history(history_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        delete(ConversationHistory).where(ConversationHistory.id == UUID(history_id))
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="History entry not found")
    return {"status": "deleted"}


@router.get("/export/pdf")
async def export_history_pdf(
    language: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    query = select(ConversationHistory).order_by(ConversationHistory.timestamp.desc())
    if language:
        query = query.where(ConversationHistory.language == language)

    result = await db.execute(query)
    rows = result.scalars().all()

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("SIGNVERSE - Conversation History")
    y = 750

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "SIGNVERSE - Conversation History")
    y -= 30
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, y, f"Exported: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    y -= 30

    for row in rows:
        if y < 80:
            pdf.showPage()
            y = 750

        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(50, y, f"[{row.timestamp.strftime('%Y-%m-%d %H:%M')}]")
        y -= 15
        pdf.setFont("Helvetica", 10)
        pdf.drawString(50, y, f"Signs: {row.raw_sequence}")
        y -= 15
        pdf.drawString(50, y, f"Sentence: {row.generated_sentence}")
        y -= 15
        if row.translated_sentence:
            pdf.drawString(50, y, f"Translation: {row.translated_sentence}")
            y -= 15
        y -= 10

    pdf.save()
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=signtalk_history.pdf"},
    )
