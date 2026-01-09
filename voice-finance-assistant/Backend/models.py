from pydantic import BaseModel
from typing import Optional, Dict


class AuthRequest(BaseModel):
    user_id: str


class AuthResponse(BaseModel):
    token: str


class VoiceRequest(BaseModel):
    user_id: str
    # text may be provided by the frontend or transcribed server-side from audio
    text: Optional[str] = None
    # base64-encoded WAV/PCM audio (optional)
    audio_b64: Optional[str] = None
    confirm_token: Optional[str] = None


class VoiceResponse(BaseModel):
    intent: str
    response: str
    requires_confirmation: Optional[bool] = False
    confirmation_id: Optional[str] = None
    entities: Optional[Dict] = None
    # authorization info for audio-based requests
    authorized: Optional[bool] = True
    verify_score: Optional[float] = None


class EnrollRequest(BaseModel):
    user_id: str
    # base64-encoded WAV audio to enroll voiceprint
    audio_b64: str


class VoiceAnalysisResponse(BaseModel):
    is_enrolled: bool
    verified: bool
    score: Optional[float] = None
    transcription: Optional[str] = None
    message: Optional[str] = None


class PredictionEnrollRequest(BaseModel):
    user_id: str
    # List of sample commands from the user (at least 3)
    sample_commands: list[str]


class PredictionEnrollResponse(BaseModel):
    status: str  # "enrolled" or "failed"
    message: str
    samples_stored: int


class PredictionVerifyRequest(BaseModel):
    user_id: str
    # Command text to verify against user's pattern
    command: str
    # Confidence threshold (0.0-1.0), default 0.5
    threshold: Optional[float] = 0.5


class PredictionVerifyResponse(BaseModel):
    is_valid: bool  # True if command matches user pattern
    confidence: float  # 0.0-1.0 confidence score
    reason: str  # Explanation of the prediction
    user_enrolled: bool  # Whether user has prediction model

