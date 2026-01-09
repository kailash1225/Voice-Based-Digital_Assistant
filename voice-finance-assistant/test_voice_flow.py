#!/usr/bin/env python3
"""
Test script to verify the complete voice authentication flow.
Run this to validate that voice enrollment and verification are working correctly.
"""

import os
import sys
import requests
import json

API_BASE = 'http://127.0.0.1:8000'
DEMO_USER = 'kailash'

def test_login():
    """Test 1: Login and get token"""
    print("\n" + "="*60)
    print("TEST 1: Login and get token")
    print("="*60)
    
    res = requests.post(
        f'{API_BASE}/auth/login',
        json={'user_id': DEMO_USER},
        headers={'Content-Type': 'application/json'}
    )
    
    if res.status_code != 200:
        print(f"❌ Login failed: {res.status_code}")
        print(res.text)
        return None
    
    data = res.json()
    token = data.get('token')
    print(f"✅ Login successful")
    print(f"   Token: {token[:16]}...")
    return token

def test_voice_assistant_without_enrollment(token):
    """Test 2: Try to use assistant without enrollment"""
    print("\n" + "="*60)
    print("TEST 2: Try to use assistant without voice enrollment")
    print("="*60)
    
    res = requests.post(
        f'{API_BASE}/voice-assistant',
        json={
            'user_id': DEMO_USER,
            'text': 'What is my balance?'
        },
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    )
    
    data = res.json()
    print(f"Status: {res.status_code}")
    print(f"Intent: {data.get('intent')}")
    print(f"Response: {data.get('response')}")
    print(f"Authorized: {data.get('authorized', True)}")
    
    # Should work fine with text (no voice verification)
    if res.status_code == 200:
        print("✅ Text-based command works (no voice verification needed)")
    else:
        print("❌ Text-based command failed")

def test_voice_assistant_with_audio_no_enrollment(token):
    """Test 3: Try to use assistant with audio without enrollment"""
    print("\n" + "="*60)
    print("TEST 3: Try audio command without voice enrollment")
    print("="*60)
    
    # Create a dummy WAV file for testing
    dummy_wav = b'RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00'
    
    import base64
    audio_b64 = base64.b64encode(dummy_wav).decode()
    
    res = requests.post(
        f'{API_BASE}/voice-assistant',
        json={
            'user_id': DEMO_USER,
            'audio_b64': f'data:audio/wav;base64,{audio_b64}'
        },
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    )
    
    data = res.json()
    print(f"Status: {res.status_code}")
    print(f"Intent: {data.get('intent')}")
    print(f"Response: {data.get('response')}")
    print(f"Authorized: {data.get('authorized', True)}")
    
    # Should return unauthorized (not enrolled)
    if data.get('authorized') == False or data.get('intent') == 'unauthorized':
        print("✅ Correctly identified unregistered voice (not enrolled)")
    else:
        print("⚠️  Unexpected response")

def test_check_voiceprint():
    """Test 4: Check if voiceprint file exists"""
    print("\n" + "="*60)
    print("TEST 4: Check for enrolled voiceprints")
    print("="*60)
    
    voice_dir = os.path.join(os.path.dirname(__file__), 'Backend', 'voice_data')
    if os.path.exists(voice_dir):
        files = os.listdir(voice_dir)
        if files:
            print(f"✅ Found {len(files)} enrolled voices:")
            for f in files:
                print(f"   - {f}")
        else:
            print("⚠️  No enrolled voices yet. Use the frontend 'Record' button to enroll.")
    else:
        print("⚠️  Voice data directory not found. No enrollments yet.")

def main():
    print("\n🔐 Voice Finance Assistant - Authentication Flow Test")
    print("======================================================\n")
    
    # Test connectivity
    print("Checking backend connectivity...")
    try:
        res = requests.get(f'{API_BASE}/docs', timeout=2)
        print(f"✅ Backend is reachable at {API_BASE}")
    except:
        print(f"❌ Cannot reach backend at {API_BASE}")
        print("   Make sure to start the backend: uvicorn Backend.main:app --host 127.0.0.1 --port 8000")
        return
    
    # Run tests
    token = test_login()
    if not token:
        return
    
    test_voice_assistant_without_enrollment(token)
    test_voice_assistant_with_audio_no_enrollment(token)
    test_check_voiceprint()
    
    print("\n" + "="*60)
    print("NEXT STEPS:")
    print("="*60)
    print("1. Open http://127.0.0.1:8001/Frontend/index.html in Chrome")
    print("2. Allow microphone access when prompted")
    print("3. Click 'Record (Multi-Sample)' button")
    print("4. Record 3 voice samples (speak ~3 seconds each)")
    print("5. Click 'Start' button and give voice commands")
    print("6. Bot will verify your voice and process commands")
    print("="*60 + "\n")

if __name__ == '__main__':
    main()
