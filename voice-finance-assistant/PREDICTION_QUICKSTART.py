#!/usr/bin/env python3
"""
QUICK START GUIDE - ML Prediction Engine

This script shows you step-by-step how to set up and use the prediction engine.
"""

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


print_section("ML PREDICTION ENGINE - QUICK START")

print("""
Your voice finance assistant now has SMART USER VERIFICATION! 🧠

Here's what it does:

1️⃣  LEARN: You provide sample commands
   "what is my balance"
   "show recent transactions"
   "check my spending"

2️⃣  STORE: The system learns your typical behavior patterns

3️⃣  VERIFY: When you give new commands, the system checks:
   ✅ Does this match your normal behavior?
   ✅ Is this a suspicious/unusual command?

4️⃣  PROTECT: Blocks commands that don't match your pattern
   (Prevents someone else from using your account!)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")

print_section("STEP 1: Install Dependencies")

print("""
Make sure scikit-learn is installed:

    pip install scikit-learn

Or if you use the requirements file:

    pip install -r Backend/requirements.txt
""")

print_section("STEP 2: Start Your Backend Server")

print("""
    python -m Backend.main

Or with uvicorn:

    uvicorn Backend.main:app --reload
""")

print_section("STEP 3: Run the Demo Script")

print("""
    python test_prediction_engine.py

This will show you how the system works end-to-end.
""")

print_section("STEP 4: Use in Your Application")

print("""
In your frontend, after getting a token:

A) ENROLL USER (first time):

   POST /prediction-enroll
   {
     "user_id": "kailash",
     "sample_commands": [
       "what is my balance",
       "show recent transactions",
       "check my spending"
     ]
   }

B) VERIFY COMMANDS (every time):

   POST /prediction-verify
   {
     "user_id": "kailash",
     "command": "what is my balance",
     "threshold": 0.5
   }

   Response:
   {
     "is_valid": true,           ✅ Safe to execute
     "confidence": 0.89,         89% confidence
     "reason": "..."
   }

C) USE ENHANCED VOICE ASSISTANT:

   POST /voice-assistant-with-prediction?threshold=0.5
   {
     "user_id": "kailash",
     "text": "what is my balance",
     "audio_b64": "..."          (optional voice audio)
   }

   The system now:
   ✅ Verifies voice (if audio)
   ✅ Predicts user behavior
   ✅ Blocks if suspicious
   ✅ Executes if safe
""")

print_section("🎯 Key Concepts")

print("""
THRESHOLD (0.0 to 1.0):
  
  0.3 - Very lenient (rarely blocks, but less secure)
  0.5 - Balanced (default, recommended)
  0.75 - Very strict (blocks more, more secure but false positives)

CONFIDENCE (0.0 to 1.0):
  
  0.0 = Definitely fraud
  0.5 = Uncertain
  1.0 = Definitely legitimate

IS_VALID (true/false):
  
  true  = Safe to execute command
  false = Block this command (looks suspicious!)
""")

print_section("📊 What Gets Stored")

print("""
Each user has 3 files in Backend/prediction_data/:

1. {user_id}_history.json
   → All the user's commands

2. {user_id}_vectorizer.pkl  
   → How to convert text to numbers

3. {user_id}_model.pkl
   → The ML model that detects anomalies

These are used to verify future commands.
""")

print_section("❓ Common Questions")

print("""
Q: What if a legitimate command gets blocked?
A: Lower the threshold (e.g., 0.3 instead of 0.5)
   Or add more diverse sample commands during enrollment

Q: Is it secure?
A: It's one layer of security. Use with voice verification too!

Q: Can the system learn from new commands?
A: Yes! Valid commands are added to history automatically
   Model retrains every 5 new commands

Q: What if I want to reset a user?
A: Delete Backend/prediction_data/{user_id}_* files

Q: Can this work without voice?
A: Yes! You can use text-only commands for verification
   Just call /prediction-verify or /voice-assistant-with-prediction
""")

print_section("🚀 Next Steps")

print("""
1. Run the test script to see it working:
   python test_prediction_engine.py

2. Read the full guide:
   ML_PREDICTION_GUIDE.md

3. Integrate into your frontend:
   - Call /prediction-enroll on user setup
   - Call /prediction-verify before sensitive commands
   - OR use /voice-assistant-with-prediction for everything

4. Monitor and tune:
   - Watch false positive/negative rates
   - Adjust threshold if needed
   - Add more sample commands for new users
""")

print_section("📚 Files Reference")

print("""
Main Files:
  Backend/user_prediction_engine.py    → ML model implementation
  Backend/main.py                      → API endpoints
  Backend/models.py                    → Request/response schemas
  test_prediction_engine.py            → Demo script
  ML_PREDICTION_GUIDE.md               → Full documentation
  Backend/prediction_data/             → User data storage

Generated User Files:
  Backend/prediction_data/{user_id}_history.json
  Backend/prediction_data/{user_id}_vectorizer.pkl
  Backend/prediction_data/{user_id}_model.pkl
""")

print(f"\n{'='*60}")
print("✅ You're all set! Run: python test_prediction_engine.py")
print(f"{'='*60}\n")
