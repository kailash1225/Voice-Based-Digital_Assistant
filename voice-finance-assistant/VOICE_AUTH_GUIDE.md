# Voice Finance Assistant - Voice Authentication Guide

## 🔐 How It Works (Siri-Like Flow)

### Step 1: Voice Enrollment (One-Time Setup)
1. Open **http://127.0.0.1:8001/Frontend/index.html** in Chrome
2. Click **"Record (Multi-Sample)"** button
3. Record **3 voice samples** (speak naturally for ~3 seconds each)
   - Sample 1: "My account balance please"
   - Sample 2: "Show recent transactions"
   - Sample 3: "Any bills this month"
4. System stores your unique voice fingerprint (MFCC features)

### Step 2: Voice Command Input
1. After enrollment, click **"Start"** button (mic icon)
2. Speak a command like:
   - "What is my balance?"
   - "Show my last 3 transactions"
   - "How much did I spend this month?"
   - "Any bills due?"

### Step 3: Voice Authentication (Backend)
1. Frontend sends your audio + user_id to backend
2. Backend **analyzes** your voice:
   - Extracts MFCC (Mel-frequency cepstral coefficients) features
   - Compares with stored voiceprint using **cosine similarity**
   - Calculates match score (0.0 to 1.0)
3. **Decision:**
   - Score ≥ 0.65 → ✅ **AUTHORIZED** → Process command
   - Score < 0.65 → ❌ **UNAUTHORIZED** → "Access Denied. Try again."
   - Not enrolled → ⚠️ **NOT ENROLLED** → "Voice not enrolled. Please enroll first."

### Step 4: Command Execution (If Authorized)
- Bot analyzes your command text
- Executes the finance operation
- Returns result in voice + text

---

## 📊 Architecture

### Backend (`Backend/voice_auth.py`)
```python
enroll_voice(user_id, wav_bytes)
  ↓
  Extract MFCC features → Store as .npy file
  
verify_voice(user_id, wav_bytes, threshold=0.65)
  ↓
  Extract MFCC features from current audio
  ↓
  Compare with stored voiceprint (cosine similarity)
  ↓
  Return: (is_authorized: bool, score: float)
```

### API Endpoints

#### 1. **POST /voice-enroll**
Enroll a voice sample
```json
{
  "user_id": "kailash",
  "audio_b64": "data:audio/wav;base64,..."
}
```
Response: `{"status": "ok", "message": "voice enrolled"}`

#### 2. **POST /voice-assistant**
Send voice command (with audio verification)
```json
{
  "user_id": "kailash",
  "audio_b64": "data:audio/wav;base64,..."
}
```
Response:
```json
{
  "intent": "check_balance",
  "response": "Your balance is ₹25000",
  "authorized": true,
  "verify_score": 0.78
}
```

If **unauthorized**:
```json
{
  "intent": "unauthorized",
  "response": "Invalid user voice. Access denied.",
  "authorized": false,
  "verify_score": 0.42
}
```

#### 3. **POST /voice-analyze**
Analyze audio without processing commands
```json
{
  "user_id": "kailash",
  "audio_b64": "data:audio/wav;base64,..."
}
```
Response:
```json
{
  "is_enrolled": true,
  "verified": true,
  "score": 0.78,
  "transcription": "Show my balance",
  "message": null
}
```

---

## 🎯 User Experience

### Enrollment Flow
```
🎤 Record Button (Multi-Sample)
     ↓
[Recording Sample 1...] → Speak 3 seconds
     ↓
[Recording Sample 2...] → Speak 3 seconds
     ↓
[Recording Sample 3...] → Speak 3 seconds
     ↓
✅ Voice enrolled! Ready for commands
```

### Command Flow
```
🎙️ Start (Mic) Button
     ↓
[Recording...] → Speak your command
     ↓
📝 Intent detected: check_balance
     ↓
🔐 Analyzing voice...
     ↓
Score: 0.78 ✅ AUTHORIZED
     ↓
💬 "Your balance is ₹25000"
🎵 [Bot speaks in female voice]
```

### Unauthorized Flow
```
🎙️ Start (Mic) Button
     ↓
[Recording...] → Different person speaks
     ↓
📝 Intent detected: check_balance
     ↓
🔐 Analyzing voice...
     ↓
Score: 0.42 ❌ UNAUTHORIZED
     ↓
🔒 "ACCESS DENIED. Try again."
```

---

## 🔧 Configuration

### Voice Verification Threshold
Located in `Backend/voice_auth.py`:
```python
def verify_voice(user_id: str, wav_bytes: bytes, threshold: float = 0.65):
```

- **0.65** = Current (tolerant, accepts voice variations)
- **0.70** = Stricter (more rejections)
- **0.60** = More permissive (more false acceptances)

### Bot Voice
Located in `Frontend/script.js` - `speak()` function:
```javascript
const femaleVoice = voices.find(v => v.name.includes('female'));
u.pitch = 1.2;    // Slightly higher pitch
u.rate = 0.9;     // Slightly slower for clarity
```

---

## 📁 File Structure

```
Backend/
  ├── voice_auth.py          # MFCC extraction, enrollment, verification
  ├── main.py                # FastAPI endpoints
  └── voice_data/            # Stored voiceprints (.npy files)
      └── kailash.npy        # Example: user voiceprint

Frontend/
  ├── index.html             # UI with Record button
  ├── script.js              # Audio recording, WAV encoding
  └── style.css              # Styling
```

---

## 🚀 Quick Start

### 1. Start Backend
```bash
cd c:\Users\Kailash\OneDrive\Documents\voice-finance-assistant
.venv\Scripts\Activate.ps1
uvicorn Backend.main:app --host 127.0.0.1 --port 8000
```

### 2. Start Frontend Server
```bash
python -m http.server 8001
```

### 3. Open in Chrome
```
http://127.0.0.1:8001/Frontend/index.html
```

### 4. Test Flow
- Click "Record (Multi-Sample)" → Record 3 samples
- Click "Start" → Speak commands
- Bot responds in female voice with results

---

## 🧪 Testing

Run the automated test:
```bash
python test_voice_flow.py
```

This tests:
- Backend connectivity
- Login flow
- Text-based commands (no voice verification)
- Audio command handling
- Voiceprint enrollment status

---

## 🎙️ Voice Characteristics

The bot voice is **female** with:
- **Pitch**: 1.2 (slightly higher)
- **Rate**: 0.9 (slightly slower)
- **Language**: en-US
- **Voice**: System's best female voice (Sara, Zira, etc.)

---

## 🔍 Troubleshooting

### "Unable to reach backend for login"
- ✅ Ensure backend is running on port 8000
- ✅ Use http:// NOT file:// for frontend
- ✅ Both servers must be running

### "Voice not enrolled"
- ✅ Click "Record (Multi-Sample)" and record 3 samples
- ✅ Wait for "✅ Voice enrolled! Ready for commands"

### "Access Denied" when you should be authorized
- ✅ Enroll again (click "Record" 3 times)
- ✅ Speak clearly and naturally
- ✅ Use quiet environment (minimize background noise)

### No audio captured
- ✅ Check microphone permissions
- ✅ Allow microphone access in browser
- ✅ Try different browser (Chrome recommended)

---

## 📊 Demo Commands

After enrollment, try:
- "What is my balance?" → Returns ₹25000
- "Show my last 3 transactions"
- "How much did I spend this month?"
- "Any bills due?"

---

**Status**: ✅ Ready for testing
**Voice Authentication**: ✅ Active
**Backend**: ✅ Running
**Frontend**: ✅ Running
