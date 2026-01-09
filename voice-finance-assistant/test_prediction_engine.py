"""
Demo script showing how to use the ML prediction engine.

This shows:
1. How to enroll a user with sample commands
2. How to verify new commands against the user's pattern
3. How to use the enhanced voice assistant with prediction
"""

import requests
import json

# API BASE URL (adjust if needed)
BASE_URL = "http://localhost:8000"

# Test user
USER_ID = "kailash"

# ============== STEP 1: LOGIN ==============
print("\n=== STEP 1: LOGIN ===")
login_resp = requests.post(f"{BASE_URL}/auth/login", json={"user_id": USER_ID})
print(login_resp.json())
token = login_resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}
print(f"Token: {token}")

# ============== STEP 2: ENROLL USER PREDICTION PATTERN ==============
print("\n=== STEP 2: ENROLL USER PREDICTION PATTERN ===")
print("Enrolling user with sample commands...")

sample_commands = [
    "what is my current balance",
    "show me my recent transactions",
    "how much have I spent this month",
    "tell me my account balance",
    "show my transaction history",
    "what are my expenses",
]

enroll_resp = requests.post(
    f"{BASE_URL}/prediction-enroll",
    json={
        "user_id": USER_ID,
        "sample_commands": sample_commands
    },
    headers=headers
)

print("Enrollment Response:")
print(json.dumps(enroll_resp.json(), indent=2))

# ============== STEP 3: VERIFY LEGITIMATE COMMANDS ==============
print("\n=== STEP 3: VERIFY LEGITIMATE COMMANDS ===")
print("Testing commands that match user pattern...")

legitimate_commands = [
    "what's my balance",
    "show transactions",
    "check my spending",
]

for cmd in legitimate_commands:
    verify_resp = requests.post(
        f"{BASE_URL}/prediction-verify",
        json={
            "user_id": USER_ID,
            "command": cmd,
            "threshold": 0.5
        },
        headers=headers
    )
    result = verify_resp.json()
    print(f"\n  Command: '{cmd}'")
    print(f"  Valid: {result['is_valid']}")
    print(f"  Confidence: {result['confidence']:.2%}")
    print(f"  Reason: {result['reason']}")

# ============== STEP 4: VERIFY SUSPICIOUS COMMANDS ==============
print("\n=== STEP 4: VERIFY SUSPICIOUS COMMANDS ===")
print("Testing commands that DON'T match user pattern...")

suspicious_commands = [
    "transfer 10000 to unknown account",
    "delete all my data",
    "sell all my stocks",
]

for cmd in suspicious_commands:
    verify_resp = requests.post(
        f"{BASE_URL}/prediction-verify",
        json={
            "user_id": USER_ID,
            "command": cmd,
            "threshold": 0.5
        },
        headers=headers
    )
    result = verify_resp.json()
    print(f"\n  Command: '{cmd}'")
    print(f"  Valid: {result['is_valid']}")
    print(f"  Confidence: {result['confidence']:.2%}")
    print(f"  Reason: {result['reason']}")

# ============== STEP 5: USE VOICE ASSISTANT WITH PREDICTION ==============
print("\n=== STEP 5: VOICE ASSISTANT WITH PREDICTION ===")
print("Testing enhanced voice assistant (text-only for demo)...")

test_commands = [
    "what is my balance",
    "transfer 5000 to john",
]

for cmd in test_commands:
    voice_resp = requests.post(
        f"{BASE_URL}/voice-assistant-with-prediction?threshold=0.5",
        json={
            "user_id": USER_ID,
            "text": cmd,
            "audio_b64": None,  # Text-only for demo
        },
        headers=headers
    )
    result = voice_resp.json()
    print(f"\n  Command: '{cmd}'")
    print(f"  Intent: {result['intent']}")
    print(f"  Authorized: {result['authorized']}")
    print(f"  Response: {result['response']}")

print("\n✅ Demo complete!")
