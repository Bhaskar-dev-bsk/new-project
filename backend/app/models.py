import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, Integer, String, Text,
    ForeignKey, ARRAY, JSON,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Session(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    camera_source = Column(String(50))
    camera_type = Column(String(20), default="webcam")
    camera_url = Column(Text)
    status = Column(String(20), default="active")
    started_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    ended_at = Column(DateTime(timezone=True))

    history = relationship("ConversationHistory", back_populates="session")


class ConversationHistory(Base):
    __tablename__ = "conversation_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=True)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    timestamp = Column(DateTime(timezone=True), default=datetime.utcnow)
    detected_words = Column(ARRAY(Text), nullable=False)
    raw_sequence = Column(Text, nullable=False)
    generated_sentence = Column(Text, nullable=False)
    translated_sentence = Column(Text)
    language = Column(String(10), default="en")
    confidence_avg = Column(Float)
    audio_file_path = Column(Text)
    is_emergency = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    session = relationship("Session", back_populates="history")


class VideoJob(Base):
    __tablename__ = "video_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(Text, nullable=False)
    status = Column(String(20), default="pending")
    language = Column(String(10), default="en")
    results = Column(JSONB)
    error_message = Column(Text)
    estimated_duration_seconds = Column(Integer)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    completed_at = Column(DateTime(timezone=True))


class EmergencyAlert(Base):
    __tablename__ = "emergency_alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=True)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    alert_type = Column(String(50), nullable=False)
    gesture_sequence = Column(ARRAY(Text), nullable=False)
    message = Column(Text)
    location_lat = Column(Float)
    location_lng = Column(Float)
    status = Column(String(20), default="active")
    notified_contacts = Column(ARRAY(Text))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    resolved_at = Column(DateTime(timezone=True))
