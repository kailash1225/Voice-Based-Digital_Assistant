# ML Prediction Engine - User Behavior Verification

## Overview

The ML Prediction Engine adds an extra layer of security to your voice finance assistant. It **analyzes and learns from user commands** to detect if new requests match the user's typical behavior patterns.

### Key Features

✅ **Pattern Learning**: Stores and learns from user's command history  
✅ **Anomaly Detection**: Uses Isolation Forest ML algorithm to detect suspicious commands  
✅ **Continuous Learning**: Improves accuracy as user gives more commands  
✅ **Confidence Scoring**: Returns 0.0-1.0 confidence score for each command  
✅ **Threshold Control**: Adjustable sensitivity (strict vs lenient matching)  

---

## How It Works

### Phase 1: User Enrollment

When you first set up a user, you provide **sample commands** that represent their typical behavior:

```
Sample Commands:
- "what is my balance"
- "show recent transactions"
- "how much have I spent"
```

The engine:
1. Converts text to numerical features using TF-IDF vectorization
2. Trains an Isolation Forest model on these features
3. Stores the model for future comparisons

### Phase 2: Command Verification

When a new command comes in:

```
New Command: "transfer 10000 to unknown account"
```

The engine:
1. Vectorizes the new command
2. Runs it through the trained model
3. Returns a score (0.0 = likely fraud, 1.0 = definitely legitimate)
4. **Blocks command if score is below threshold**

### Phase 3: Continuous Learning

As the user gives more commands, the model improves:
- Every new command is added to history
- Model is periodically retrained (every 5 commands)
- Accuracy increases over time

---

## API Endpoints

### 1. Enroll User Pattern

**Endpoint**: `POST /prediction-enroll`

**Purpose**: Register a user's command patterns for future verification.

**Request**:
```json
{
  "user_id": "kailash",
  "sample_commands": [
    "what is my balance",
    "show recent transactions",
    "check my spending",
    "tell me my expenses",
    "how much did I spend last month"
  ]
}
```

**Requirements**:
- Minimum 3 sample commands
- Commands should represent typical user behavior
- Commands should be in lowercase, natural language

**Response** (Success):
```json
{
  "status": "enrolled",
  "message": "User pattern enrolled with 5 samples",
  "samples_stored": 5
}
```

**Response** (Failed):
```json
{
  "status": "failed",
  "message": "Need at least 3 sample commands for enrollment",
  "samples_stored": 0
}
```

---

### 2. Verify Command

**Endpoint**: `POST /prediction-verify`

**Purpose**: Check if a new command matches the user's pattern.

**Request**:
```json
{
  "user_id": "kailash",
  "command": "what is my account balance",
  "threshold": 0.5
}
```

**Parameters**:
- `user_id`: The user to verify against
- `command`: The command text to verify
- `threshold`: Confidence threshold (0.0-1.0)
  - **0.3-0.4** = Very lenient (few false positives, more false negatives)
  - **0.5** = Balanced (default)
  - **0.7-0.8** = Strict (fewer false negatives, more false positives)

**Response** (Legitimate Command):
```json
{
  "is_valid": true,
  "confidence": 0.89,
  "reason": "Command matches user pattern (confidence: 0.89)",
  "user_enrolled": true
}
```

**Response** (Suspicious Command):
```json
{
  "is_valid": false,
  "confidence": 0.12,
  "reason": "Command looks suspicious - doesn't match user pattern (anomaly score: -1.23)",
  "user_enrolled": true
}
```

---

### 3. Voice Assistant with Prediction

**Endpoint**: `POST /voice-assistant-with-prediction?threshold=0.5`

**Purpose**: Enhanced voice command processing with built-in user verification.

**Request**:
```json
{
  "user_id": "kailash",
  "text": "what is my balance",
  "audio_b64": null,
  "confirm_token": null
}
```

**Flow**:
1. ✅ Voice verification (if audio provided)
2. ✅ Prediction verification (against learned pattern)
3. ✅ Intent recognition
4. ✅ Command execution (if both pass)

**Response** (Authorized):
```json
{
  "intent": "check_balance",
  "response": "Your balance is $5,234.50",
  "authorized": true,
  "verify_score": 0.92,
  "entities": {}
}
```

**Response** (Blocked by Prediction):
```json
{
  "intent": "unauthorized",
  "response": "Command failed behavioral verification. This command looks suspicious and does not match your typical behavior. Confidence: 15.23%. Please contact support if this was legitimate.",
  "authorized": false,
  "verify_score": null,
  "entities": {}
}
```

---

## Usage Examples

### Python Example

```python
import requests

BASE_URL = "http://localhost:8000"
USER_ID = "kailash"

# Get auth token
login = requests.post(f"{BASE_URL}/auth/login", json={"user_id": USER_ID})
token = login.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Step 1: Enroll with sample commands
requests.post(
    f"{BASE_URL}/prediction-enroll",
    json={
        "user_id": USER_ID,
        "sample_commands": [
            "what is my balance",
            "show recent transactions",
            "check my spending"
        ]
    },
    headers=headers
)

# Step 2: Verify a new command
verify = requests.post(
    f"{BASE_URL}/prediction-verify",
    json={
        "user_id": USER_ID,
        "command": "what is my account balance",
        "threshold": 0.5
    },
    headers=headers
)

result = verify.json()
if result['is_valid']:
    print(f"✅ Command allowed ({result['confidence']:.0%} confidence)")
else:
    print(f"❌ Command blocked ({result['confidence']:.0%} confidence)")
```

### JavaScript/Frontend Example

```javascript
const BASE_URL = "http://localhost:8000";
const USER_ID = "kailash";
let token = null;

// Step 1: Login
async function login() {
  const res = await fetch(`${BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: USER_ID })
  });
  token = (await res.json()).token;
}

// Step 2: Enroll prediction pattern
async function enrollPrediction() {
  const res = await fetch(`${BASE_URL}/prediction-enroll`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": `Bearer ${token}`
    },
    body: JSON.stringify({
      user_id: USER_ID,
      sample_commands: [
        "what is my balance",
        "show recent transactions",
        "check my spending"
      ]
    })
  });
  console.log(await res.json());
}

// Step 3: Verify command
async function verifyCommand(command) {
  const res = await fetch(`${BASE_URL}/prediction-verify`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": `Bearer ${token}`
    },
    body: JSON.stringify({
      user_id: USER_ID,
      command: command,
      threshold: 0.5
    })
  });
  return await res.json();
}

// Usage
await login();
await enrollPrediction();
const result = await verifyCommand("what is my balance");
console.log(`Valid: ${result.is_valid}, Confidence: ${result.confidence.toFixed(0)}%`);
```

---

## Security Considerations

### ✅ What It Protects Against

- **Account Takeover**: Detects when someone else tries to issue commands
- **Prompt Injection**: Suspicious commands that don't match user patterns
- **Insider Threats**: Commands that deviate from normal behavior
- **Social Engineering**: Unusual request patterns

### ⚠️ Limitations

- **Not bulletproof**: Determined attackers who study user patterns might bypass
- **New users**: Limited data for very new users (need 3+ samples)
- **Adaptive attacks**: Models can be fooled if attacker has access to training data
- **False positives**: Legitimate commands might be blocked (adjust threshold if needed)

### 🔒 Best Practices

1. **Combine with other security**:
   - Always use voice verification alongside prediction
   - Use multi-factor authentication for sensitive operations
   - Require confirmation tokens for financial transfers

2. **Threshold tuning**:
   - Start with 0.5 (balanced)
   - Adjust based on false positive rate
   - Higher threshold = stricter, fewer false positives
   - Lower threshold = more lenient, more false positives

3. **Continuous monitoring**:
   - Review blocked commands
   - Monitor false positive/negative rates
   - Update user patterns periodically

---

## Configuration

### Adjusting Sensitivity

The `threshold` parameter controls strictness:

```python
# Lenient - rarely blocks legitimate commands (more risk)
/prediction-verify?threshold=0.3

# Balanced - good security without too many false blocks
/prediction-verify?threshold=0.5

# Strict - blocks more suspicious commands (fewer false positives)
/prediction-verify?threshold=0.75
```

### Model Parameters (Advanced)

Edit `user_prediction_engine.py` to adjust:

```python
# In enroll_user_pattern():
self.vectorizer = TfidfVectorizer(
    max_features=100,      # Number of features from text
    lowercase=True,
    stop_words='english',
    ngram_range=(1, 2)     # 1-word and 2-word phrases
)

self.model = IsolationForest(
    contamination=0.1,     # 10% of data considered anomalies
    n_estimators=100,      # Number of trees
    random_state=42
)
```

---

## Data Storage

User prediction models are stored in:

```
Backend/prediction_data/
├── {user_id}_history.json      # Command history
├── {user_id}_vectorizer.pkl    # TF-IDF vectorizer
└── {user_id}_model.pkl         # Isolation Forest model
```

Each user has:
- **History**: List of all verified commands
- **Vectorizer**: Converts text to numerical features
- **Model**: Trains on features to detect anomalies

---

## Testing

Run the demo script:

```bash
python test_prediction_engine.py
```

This will:
1. Login with a test user
2. Enroll with sample commands
3. Verify legitimate commands ✅
4. Verify suspicious commands (should be blocked) ❌
5. Test the enhanced voice assistant

---

## Troubleshooting

### Q: Model says legitimate command is suspicious?
**A**: Lower the threshold or add more diverse sample commands during enrollment.

### Q: Model blocks too many commands?
**A**: 
- Lower the threshold to 0.3-0.4
- Re-enroll with more diverse sample commands
- Model needs more data (more user interactions)

### Q: What if user hasn't been enrolled?
**A**: The system gracefully skips prediction and just uses voice + intent recognition.

### Q: Can I update the enrolled pattern?
**A**: Yes, call `/prediction-enroll` again with new sample commands to re-enroll.

### Q: How do I reset a user's data?
**A**: Delete the files in `Backend/prediction_data/{user_id}_*` and restart.

---

## Future Improvements

- 🔄 **Multi-modal ML**: Combine voice features + text features
- 🧠 **Deep Learning**: Use LSTM/Transformer models for better accuracy
- 📊 **Analytics Dashboard**: Visualize user patterns and anomalies
- 🚨 **Real-time Alerts**: Notify user of suspicious activity
- 🔐 **Federated Learning**: Train models without sharing raw data
- 🎯 **Contextual Predictions**: Consider time, location, device, etc.
