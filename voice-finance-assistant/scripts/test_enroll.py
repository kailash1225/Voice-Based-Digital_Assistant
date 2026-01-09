import base64, io, requests, math, struct
import wave

# generate 1s 16kHz sine 440Hz
sr=16000
duration=1.0
freq=440.0
samples = [int(32767*0.2*math.sin(2*math.pi*freq*i/sr)) for i in range(int(sr*duration))]
buf = io.BytesIO()
with wave.open(buf, 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(struct.pack('<' + 'h'*len(samples), *samples))
wav_bytes = buf.getvalue()
# login
r = requests.post('http://127.0.0.1:8000/auth/login', json={'user_id':'kailash'})
print('login', r.status_code, r.text)
token = r.json()['token']
# enroll
b64 = base64.b64encode(wav_bytes).decode('ascii')
payload = {'user_id':'kailash', 'audio_b64': 'data:audio/wav;base64,'+b64}
headers = {'Authorization': 'Bearer '+token, 'Content-Type': 'application/json'}
r2 = requests.post('http://127.0.0.1:8000/voice-enroll', headers=headers, json=payload)
print('enroll', r2.status_code, r2.text)
# analyze
r3 = requests.post('http://127.0.0.1:8000/voice-analyze', headers=headers, json=payload)
print('analyze', r3.status_code, r3.text)
# assistant (send audio)
r4 = requests.post('http://127.0.0.1:8000/voice-assistant', headers=headers, json=payload)
print('assistant', r4.status_code, r4.text)
