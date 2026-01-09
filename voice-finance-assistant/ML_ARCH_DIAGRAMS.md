# ML Prediction Engine - Architecture & Flow Diagrams

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    VOICE FINANCE ASSISTANT                       │
│                   (With ML Prediction)                           │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────┐
│   FRONTEND       │  1. User gives commands
│  (Web/Mobile)    │     "what is my balance"
└────────┬─────────┘
         │
         ↓
    ┌────────────┐
    │   AUDIO    │  2. Optional voice recording
    │ CONVERTER  │     (convert to text)
    └────┬───────┘
         │
         ↓
    ┌──────────────────────────────────────┐
    │  VOICE VERIFICATION (Existing)       │  3. Verify user's voice
    │  - Extract voice features (MFCC)     │     (if audio provided)
    │  - Compare with enrolled voice       │
    │  - Return verify_score               │
    └────┬─────────────────────────────────┘
         │
         ↓
    ┌──────────────────────────────────────┐
    │  ML PREDICTION (NEW!)                │  4. Check command pattern
    │  - Vectorize text (TF-IDF)           │     (is this user's behavior?)
    │  - Run through model (Isolation      │
    │    Forest)                           │
    │  - Return prediction + confidence    │
    └────┬─────────────────────────────────┘
         │
         ↓
    ┌──────────────────────────────────────┐
    │  INTENT RECOGNITION                  │  5. Understand what
    │  - Extract intent (balance, transfer)│     they want
    │  - Extract entities (amount, etc)    │
    └────┬─────────────────────────────────┘
         │
         ↓
    ┌──────────────────────────────────────┐
    │  SECURITY GATE                       │  6. Is everything OK?
    │  ✅ Voice verified?                  │     Proceed or block
    │  ✅ Prediction valid?                │
    │  ✅ Intent recognized?               │
    └────┬─────────────────────────────────┘
         │
         ├─→ ALLOW ──→ Execute command ──→ Response
         │
         └─→ BLOCK ──→ Return error ──→ Notify user
```

---

## Enrollment Flow

```
┌─────────────────────────────────┐
│ USER ENROLLMENT (First Time)    │
└─────────────────────────────────┘
         │
         ↓
┌─────────────────────────────────┐
│ Frontend sends 3+ sample        │
│ commands to /prediction-enroll  │
│                                 │
│ Sample:                         │
│ - "what is my balance"          │
│ - "show recent transactions"    │
│ - "check my spending"           │
└─────────────────────────────────┘
         │
         ↓
┌─────────────────────────────────┐
│ Backend processes:              │
│                                 │
│ 1. Text Vectorization (TF-IDF)  │
│    Convert text → numbers       │
│    [0.2, 0.5, 0.1, ...]        │
│                                 │
│ 2. Model Training (Isolation    │
│    Forest)                      │
│    Learn pattern from           │
│    sample commands              │
└─────────────────────────────────┘
         │
         ↓
┌─────────────────────────────────┐
│ Store User Model:               │
│                                 │
│ • history.json (commands)       │
│ • vectorizer.pkl (text→number)  │
│ • model.pkl (ML model)          │
└─────────────────────────────────┘
         │
         ↓
┌─────────────────────────────────┐
│ ✅ USER ENROLLED!               │
│ Ready for verification          │
└─────────────────────────────────┘
```

---

## Verification Flow

```
┌──────────────────────────────────────┐
│ NEW COMMAND COMES IN                 │
│ "what is my account balance"         │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ STEP 1: Vectorize                    │
│ Load user's TF-IDF vectorizer        │
│ Convert text to numbers:             │
│ "what is my account balance"         │
│          ↓                           │
│ [0.3, 0.6, 0.2, 0.4, ...]          │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ STEP 2: Model Prediction             │
│ Load user's Isolation Forest model   │
│ Run vector through model:            │
│ [0.3, 0.6, 0.2, 0.4, ...]          │
│          ↓                           │
│ anomaly_score = 0.85                 │
│ prediction = NORMAL (not anomaly)    │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ STEP 3: Score Calculation            │
│ Convert anomaly_score to             │
│ confidence (0.0 - 1.0):              │
│                                      │
│ Low anomaly_score  → Low confidence  │
│ High anomaly_score → High confidence │
│                                      │
│ confidence = 0.89 (89%)              │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ STEP 4: Decision                     │
│ Compare confidence vs threshold:     │
│                                      │
│ confidence (0.89) > threshold (0.5)? │
│         ↓                            │
│       YES ✅                         │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ RESPONSE:                            │
│ {                                    │
│   "is_valid": true,                  │
│   "confidence": 0.89,                │
│   "reason": "Command matches user    │
│              pattern"                │
│ }                                    │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ ✅ SAFE TO EXECUTE                   │
│ Proceed with command                 │
└──────────────────────────────────────┘
```

---

## Suspicious Command Blocked

```
┌──────────────────────────────────────┐
│ SUSPICIOUS COMMAND                   │
│ "transfer 50000 to unknown account"  │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ STEP 1-3: Same as above              │
│ Vectorize and get model prediction   │
│          ↓                           │
│ anomaly_score = -0.5                 │
│ confidence = 0.12 (12%)              │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ STEP 4: Decision                     │
│                                      │
│ confidence (0.12) > threshold (0.5)? │
│         ↓                            │
│       NO ❌                          │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ RESPONSE:                            │
│ {                                    │
│   "is_valid": false,                 │
│   "confidence": 0.12,                │
│   "reason": "Command looks           │
│              suspicious. Doesn't     │
│              match your pattern"     │
│ }                                    │
└──────────────────────────────────────┘
              │
              ↓
┌──────────────────────────────────────┐
│ ❌ COMMAND BLOCKED!                  │
│ Not executed                         │
│ User needs to contact support        │
└──────────────────────────────────────┘
```

---

## Command Confidence Spectrum

```
CONFIDENCE SCORE INTERPRETATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

0.0           0.25          0.5           0.75          1.0
 |             |             |             |             |
 ▼             ▼             ▼             ▼             ▼
FRAUD      SUSPICIOUS    UNCERTAIN     LIKELY       DEFINITELY
           RISKY                     LEGITIMATE      LEGITIMATE

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

THRESHOLD = 0.3  (LENIENT)
 ▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
  BLOCK    │                ALLOW
 
THRESHOLD = 0.5  (BALANCED)
 ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░
  BLOCK    │                ALLOW
 
THRESHOLD = 0.75 (STRICT)
 ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░
  BLOCK    │                ALLOW

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Data Flow with User Learning

```
┌─────────────────────────────────────────────────────────┐
│  INITIAL ENROLLMENT                                     │
│  Sample Commands (3+)                                   │
│  └─ "what is my balance"                                │
│  └─ "show transactions"                                 │
│  └─ "check spending"                                    │
└─────────────────────────────────────────────────────────┘
                         ↓
      ┌──────────────────────────────────────┐
      │  Train Model                         │
      │  Isolation Forest learns pattern     │
      └──────────────────────────────────────┘
                         ↓
      ┌──────────────────────────────────────┐
      │  Store in Files                      │
      │  • history.json        (3 commands)  │
      │  • vectorizer.pkl                    │
      │  • model.pkl                         │
      └──────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ WEEK 1: User gives 5 more commands                      │
│ - All verified ✅                                       │
│ - Added to history (now 8 total)                        │
│ - Model retrains (every 5 commands)                     │
│ - Files updated                                         │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ WEEK 2: User gives 10 more commands                     │
│ - All verified ✅                                       │
│ - Added to history (now 18 total)                       │
│ - Model retrains (more data = better accuracy!)         │
│ - Confidence scores improve                             │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ RESULT: MORE ACCURATE MODEL                             │
│ • Better at detecting legitimate commands               │
│ • Better at detecting suspicious commands               │
│ • Fewer false positives/negatives                       │
│ • User has better experience                            │
└─────────────────────────────────────────────────────────┘
```

---

## Integration Points

```
┌─────────────────────────────────────────┐
│ FRONTEND APPLICATION                    │
└──────────┬──────────────────────────────┘
           │
      ┌────┴────┐
      ▼         ▼
┌──────────┐  ┌──────────────────┐
│  LOGIN   │  │  USER SETUP      │
│          │  │  (First Time)    │
└──────┬───┘  └────┬─────────────┘
       │            │
       │            ↓
       │      ┌──────────────────────────┐
       │      │ /prediction-enroll       │
       │      │ (Store sample commands)  │
       │      └──────┬───────────────────┘
       │             │
       └─────┬───────┘
             │
             ↓
      ┌──────────────────┐
      │ USER READY       │
      │ (Prediction on)  │
      └─────┬────────────┘
            │
      ┌─────┴────────────────────────────┐
      │                                  │
      ▼                                  ▼
┌──────────────────────────┐  ┌─────────────────────────────┐
│ /prediction-verify       │  │ /voice-assistant-with-      │
│ (Check command)          │  │  prediction                 │
│                          │  │ (Full flow with voice +     │
│ Used for:               │  │  prediction)                │
│ - Pre-execute checks    │  │                             │
│ - Sensitive operations  │  │ Used for:                   │
│ - Custom validation     │  │ - Direct voice commands     │
│                          │  │ - Mobile app               │
└──────────────────────────┘  │ - Web chat interface       │
                              └─────────────────────────────┘
```

---

## Security Layers

```
WITHOUT ML PREDICTION:
┌─────────────────────────────────────┐
│  Request                            │
│  ↓                                  │
│  [✅ Voice Verified?]               │
│  ↓                                  │
│  [✅ Intent Recognized?]            │
│  ↓                                  │
│  Execute Command ⚠️                 │
│  (Anyone with voice could use it!)  │
└─────────────────────────────────────┘

WITH ML PREDICTION:
┌─────────────────────────────────────┐
│  Request                            │
│  ↓                                  │
│  [✅ Voice Verified?]               │
│  ├─ No → Block                      │
│  ↓ Yes                              │
│  [✅ Prediction Validated?]         │
│  ├─ No → Block (suspicious)         │
│  ↓ Yes                              │
│  [✅ Intent Recognized?]            │
│  ├─ No → Block                      │
│  ↓ Yes                              │
│  Execute Command ✅                 │
│  (Extra layer of security!)         │
└─────────────────────────────────────┘
```

---

## File Organization

```
voice-finance-assistant/
│
├── Backend/
│   ├── main.py                          ← Updated with prediction endpoints
│   ├── user_prediction_engine.py         ← NEW: ML prediction logic
│   ├── models.py                         ← Updated with prediction models
│   ├── voice_auth.py
│   ├── intent_engine.py
│   ├── auth.py
│   ├── connector.py
│   ├── requirements.txt                  ← Added scikit-learn
│   │
│   └── prediction_data/                  ← NEW: User models storage
│       ├── kailash_history.json          ← Command history
│       ├── kailash_vectorizer.pkl        ← Text vectorizer
│       └── kailash_model.pkl             ← ML model
│
├── ML_PREDICTION_GUIDE.md                ← NEW: Full documentation
├── PREDICTION_QUICKSTART.py              ← NEW: Setup guide
├── test_prediction_engine.py             ← NEW: Demo script
├── ML_ARCH_DIAGRAMS.md                   ← NEW: This file
│
└── Frontend/
    ├── index.html
    └── script.js                         ← Can be updated to use prediction
```
