from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uuid
import base64
import binascii

from Backend.models import (
    VoiceRequest, VoiceResponse, AuthRequest, AuthResponse, EnrollRequest,
    VoiceAnalysisResponse, PredictionEnrollRequest, PredictionEnrollResponse,
    PredictionVerifyRequest, PredictionVerifyResponse
)
from Backend.auth import login, get_user_for_token
from Backend.nlp import recognize_intent
from Backend.connector import (
    get_balance, get_transactions, get_expense_summary,
    get_bills, transfer_funds
)
from Backend import voice_auth
from Backend.user_prediction_engine import get_or_create_prediction_model

# ---------------- APP CONFIG ---------------- #

app = FastAPI(title="Voice Assistant Middleware (Finance)")
security = HTTPBearer()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

VOICE_THRESHOLD = 0.75   # 🔒 STRICT THRESHOLD
MIN_ENROLL_SAMPLES = 3  # 🔒 REQUIRED ENROLLMENTS

# ---------------- AUTH ---------------- #

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user = get_user_for_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing token"
        )
    return user


@app.post('/auth/login', response_model=AuthResponse)
def api_login(req: AuthRequest):
    token = login(req.user_id)
    return AuthResponse(token=token)

# ---------------- VOICE ENROLL ---------------- #

@app.post('/voice-enroll')
def voice_enroll(req: EnrollRequest, user: str = Depends(get_current_user)):

    if req.user_id != user:
        raise HTTPException(status_code=403, detail='user_id mismatch')

    audio_b64 = req.audio_b64.split(',')[-1]

    try:
        audio_bytes = base64.b64decode(audio_b64)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail='Invalid base64 audio')

    # enroll_voice MUST return total sample count
    total_samples = voice_auth.enroll_voice(req.user_id, audio_bytes)

    if total_samples < MIN_ENROLL_SAMPLES:
        return {
            "status": "partial",
            "message": f"Voice sample saved ({total_samples}/{MIN_ENROLL_SAMPLES}). Enroll more samples."
        }

    return {
        "status": "ok",
        "message": "Voice enrollment completed. Authentication enabled."
    }

# ---------------- VOICE ASSISTANT ---------------- #

@app.post('/voice-assistant', response_model=VoiceResponse)
def voice_assistant(request: VoiceRequest, user: str = Depends(get_current_user)):

    if request.user_id != user:
        raise HTTPException(status_code=403, detail='user_id mismatch')

    if not request.audio_b64:
        raise HTTPException(status_code=400, detail='Voice input required')

    audio_b64 = request.audio_b64.split(',')[-1]

    try:
        audio_bytes = base64.b64decode(audio_b64)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail='Invalid base64 audio')

    verified, score = voice_auth.verify_voice(request.user_id, audio_bytes)

    # 🔒 HARD SECURITY CHECKS
    if score is None:
        return VoiceResponse(
            intent='unauthorized',
            response='Voice not enrolled. Please enroll at least 3 samples.',
            authorized=False,
            verify_score=None,
            entities={}
        )

    if score < VOICE_THRESHOLD:
        return VoiceResponse(
            intent='unauthorized',
            response=f'Access denied. Voice mismatch (score={score:.2f})',
            authorized=False,
            verify_score=score,
            entities={}
        )

    # ✅ AUTHORIZED USER
    text = request.text or voice_auth.transcribe_audio(audio_bytes)

    if not text:
        return VoiceResponse(
            intent='unknown',
            response='Unable to recognize speech',
            authorized=True,
            verify_score=score,
            entities={}
        )

    intent, entities = recognize_intent(text)

    # Sensitive intent confirmation
    if intent == 'transfer_funds' and not request.confirm_token:
        return VoiceResponse(
            intent=intent,
            response='This is a sensitive action. Please confirm to proceed.',
            requires_confirmation=True,
            confirmation_id=str(uuid.uuid4()),
            entities=entities
        )

    # Intent execution
    if intent == 'check_balance':
        return VoiceResponse(intent=intent, response=get_balance(user), entities=entities, authorized=True)

    if intent == 'recent_transactions':
        count = entities.get('count', 5)
        return VoiceResponse(intent=intent, response=get_transactions(user, count), entities=entities, authorized=True)

    if intent == 'expense_summary':
        return VoiceResponse(intent=intent, response=get_expense_summary(user), entities=entities, authorized=True)

    if intent == 'bill_reminders':
        return VoiceResponse(intent=intent, response=get_bills(user), entities=entities, authorized=True)

    if intent == 'transfer_funds':
        amount = entities.get('amount', 0)
        to_account = entities.get('to_account', 'demo')
        result = transfer_funds(user, amount, to_account)
        return VoiceResponse(intent=intent, response=result.get("message"), entities=entities, authorized=True)

    return VoiceResponse(
        intent='unknown',
        response="Sorry, I didn't understand that command.",
        entities=entities,
        authorized=True,
        verify_score=score
    )

# ---------------- VOICE ANALYSIS ---------------- #

@app.post('/voice-analyze', response_model=VoiceAnalysisResponse)
def voice_analyze(req: VoiceRequest, user: str = Depends(get_current_user)):

    if req.user_id != user:
        raise HTTPException(status_code=403, detail='user_id mismatch')

    if not req.audio_b64:
        raise HTTPException(status_code=400, detail='audio required')

    audio_bytes = base64.b64decode(req.audio_b64.split(',')[-1])
    verified, score = voice_auth.verify_voice(req.user_id, audio_bytes)

    if score is None:
        return VoiceAnalysisResponse(
            is_enrolled=False,
            verified=False,
            score=None,
            transcription=None,
            message='Voice not enrolled'
        )

    transcription = voice_auth.transcribe_audio(audio_bytes)

    return VoiceAnalysisResponse(
        is_enrolled=True,
        verified=verified,
        score=score,
        transcription=transcription,
        message=None
    )

# ---------------- PREDICTION APIs (UNCHANGED) ---------------- #

@app.post('/prediction-enroll', response_model=PredictionEnrollResponse)
def prediction_enroll(req: PredictionEnrollRequest, user: str = Depends(get_current_user)):

    if req.user_id != user:
        raise HTTPException(status_code=403, detail='user_id mismatch')

    if len(req.sample_commands) < 3:
        raise HTTPException(status_code=400, detail='At least 3 samples required')

    model = get_or_create_prediction_model(req.user_id)
    result = model.enroll_user_pattern(req.sample_commands)

    return PredictionEnrollResponse(**result)


@app.post('/prediction-verify', response_model=PredictionVerifyResponse)
def prediction_verify(req: PredictionVerifyRequest, user: str = Depends(get_current_user)):

    if req.user_id != user:
        raise HTTPException(status_code=403, detail='user_id mismatch')

    model = get_or_create_prediction_model(req.user_id)
    is_valid, confidence, reason = model.predict_user_match(
        req.command,
        threshold=req.threshold or 0.5
    )

    return PredictionVerifyResponse(
        is_valid=is_valid,
        confidence=float(confidence),
        reason=reason,
        user_enrolled=model.model is not None
    )
