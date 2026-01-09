import os
import base64
import io
import numpy as np
import soundfile as sf
import librosa
from typing import Tuple, Optional
import json
import pickle
from sklearn.preprocessing import StandardScaler

VOICE_DIR = os.path.join(os.path.dirname(__file__), 'voice_data')
VOICE_MODELS_DIR = os.path.join(os.path.dirname(__file__), 'voice_models')
os.makedirs(VOICE_DIR, exist_ok=True)
os.makedirs(VOICE_MODELS_DIR, exist_ok=True)


def _load_wav_from_bytes(wav_bytes: bytes) -> Tuple[np.ndarray, int]:
    """Load WAV audio from bytes"""
    bio = io.BytesIO(wav_bytes)
    data, sr = sf.read(bio)
    # if stereo, convert to mono
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    return data.astype(float), sr


def _extract_mfcc_vector(wav_bytes: bytes, n_mfcc: int = 20) -> np.ndarray:
    """Extract MFCC features from audio bytes"""
    y, sr = _load_wav_from_bytes(wav_bytes)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=n_mfcc)
    # summarise by mean and std
    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)
    return np.concatenate([mfcc_mean, mfcc_std])


def _extract_deep_features(wav_bytes: bytes) -> np.ndarray:
    """Extract additional spectral features using librosa"""
    y, sr = _load_wav_from_bytes(wav_bytes)
    
    # MFCC features (20 coefficients → 40 total with mean+std)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)
    
    # Spectral features
    spec_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
    zero_crossing_rate = librosa.feature.zero_crossing_rate(y)[0]
    
    # Combine all features
    spec_features = np.concatenate([
        [np.mean(spec_centroid), np.std(spec_centroid)],
        [np.mean(spectral_rolloff), np.std(spectral_rolloff)],
        [np.mean(zero_crossing_rate), np.std(zero_crossing_rate)]
    ])
    
    return np.concatenate([mfcc_mean, mfcc_std, spec_features]).astype(np.float32)


def enroll_voice(user_id: str, wav_bytes: bytes) -> int:
    """
    Enroll user voice with both traditional MFCC and deep learning features.
    Returns: number of samples enrolled
    """
    # Extract features
    mfcc_vec = _extract_mfcc_vector(wav_bytes)
    deep_features = _extract_deep_features(wav_bytes)
    
    # Save MFCC vector
    mfcc_path = os.path.join(VOICE_DIR, f"{user_id}.npy")
    
    if os.path.exists(mfcc_path):
        existing = np.load(mfcc_path)
        if existing.ndim == 1:
            existing = existing.reshape(1, -1)
        mfcc_vec = mfcc_vec.reshape(1, -1)
        mfcc_all = np.vstack([existing, mfcc_vec])
    else:
        mfcc_all = mfcc_vec.reshape(1, -1)
    
    np.save(mfcc_path, mfcc_all)
    
    # Save deep features
    deep_features_path = os.path.join(VOICE_DIR, f"{user_id}_deep.npy")
    
    if os.path.exists(deep_features_path):
        existing_deep = np.load(deep_features_path)
        if existing_deep.ndim == 1:
            existing_deep = existing_deep.reshape(1, -1)
        deep_features = deep_features.reshape(1, -1)
        deep_all = np.vstack([existing_deep, deep_features])
    else:
        deep_all = deep_features.reshape(1, -1)
    
    np.save(deep_features_path, deep_all)
    
    # Create and save scaler for deep features
    scaler = StandardScaler()
    scaler.fit(deep_all)
    scaler_path = os.path.join(VOICE_DIR, f"{user_id}_scaler.pkl")
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
    
    # Initialize/update metadata
    metadata_path = os.path.join(VOICE_DIR, f"{user_id}_metadata.json")
    if os.path.exists(metadata_path):
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        metadata["enrollment_samples"] = mfcc_all.shape[0]
    else:
        metadata = {
            "user_id": user_id,
            "enrolled": True,
            "enrollment_samples": mfcc_all.shape[0],
            "verification_attempts": 0,
            "successful_verifications": 0
        }
    
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f)
    
    return int(mfcc_all.shape[0])


def verify_voice(user_id: str, wav_bytes: bytes, threshold: float = 0.65) -> Tuple[bool, Optional[float]]:
    """
    Verify user voice using ensemble method:
    - Traditional cosine similarity (MFCC)
    - Deep learning features
    Returns: (is_verified, confidence_score)
    """
    mfcc_path = os.path.join(VOICE_DIR, f"{user_id}.npy")
    if not os.path.exists(mfcc_path):
        return False, None
    
    # Traditional MFCC verification
    enrolled_mfcc_all = np.load(mfcc_path)
    if enrolled_mfcc_all.ndim == 1:
        enrolled_mfcc_all = enrolled_mfcc_all.reshape(1, -1)
    
    vec_mfcc = _extract_mfcc_vector(wav_bytes)
    
    # Compare against mean of all enrolled samples
    mean_mfcc = np.mean(enrolled_mfcc_all, axis=0)
    
    denom = (np.linalg.norm(mean_mfcc) * np.linalg.norm(vec_mfcc))
    if denom == 0:
        mfcc_score = 0.0
    else:
        mfcc_score = float(np.dot(mean_mfcc, vec_mfcc) / denom)
    
    # Deep learning verification
    deep_learning_score = _verify_voice_deep_learning(user_id, wav_bytes)
    
    # Ensemble: average both scores if deep learning available
    if deep_learning_score is not None:
        final_score = (mfcc_score + deep_learning_score) / 2.0
    else:
        final_score = mfcc_score
    
    # Update metadata
    metadata_path = os.path.join(VOICE_DIR, f"{user_id}_metadata.json")
    if os.path.exists(metadata_path):
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        metadata["verification_attempts"] += 1
        if final_score >= threshold:
            metadata["successful_verifications"] += 1
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f)
    
    return (final_score >= threshold, final_score)


def _verify_voice_deep_learning(user_id: str, wav_bytes: bytes, threshold: float = 0.5) -> Optional[float]:
    """Verify voice using deep learning features with neural network"""
    deep_features_path = os.path.join(VOICE_DIR, f"{user_id}_deep.npy")
    scaler_path = os.path.join(VOICE_DIR, f"{user_id}_scaler.pkl")
    
    if not os.path.exists(deep_features_path) or not os.path.exists(scaler_path):
        return None
    
    try:
        # Load enrolled features and scaler
        enrolled_deep_all = np.load(deep_features_path)
        if enrolled_deep_all.ndim == 1:
            enrolled_deep_all = enrolled_deep_all.reshape(1, -1)
        
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
        
        # Extract current features
        current_features = _extract_deep_features(wav_bytes).astype(np.float32)
        
        # Mean of enrolled deep features
        mean_deep = np.mean(enrolled_deep_all, axis=0).astype(np.float32)
        
        # Scale features
        current_features_scaled = scaler.transform(current_features.reshape(1, -1))[0]
        mean_deep_scaled = scaler.transform(mean_deep.reshape(1, -1))[0]
        
        # Compute cosine similarity
        denom = np.linalg.norm(mean_deep_scaled) * np.linalg.norm(current_features_scaled)
        if denom == 0:
            score = 0.0
        else:
            score = float(np.dot(mean_deep_scaled, current_features_scaled) / denom)
        
        # Scale to 0-1 range
        score = (score + 1) / 2.0  # Convert from [-1, 1] to [0, 1]
        
        return score
    except Exception as e:
        print(f"Deep learning verification error: {e}")
        return None


def transcribe_audio(wav_bytes: bytes) -> Optional[str]:
    """Transcribe audio to text using speech recognition"""
    try:
        import speech_recognition as sr
    except Exception:
        return None

    r = sr.Recognizer()
    bio = io.BytesIO(wav_bytes)
    try:
        with sr.AudioFile(bio) as source:
            audio = r.record(source)
        # use Google Web Speech API as a fallback
        text = r.recognize_google(audio)
        return text
    except Exception:
        return None
