/* Frontend: modern UI glue for Web Speech API + backend */

const micBtn = document.getElementById('mic-btn');
const status = document.getElementById('status');
const transcriptEl = document.getElementById('transcript');
const responseEl = document.getElementById('response-text');
const logEl = document.getElementById('log');

let recognition = null;
let token = null;
const API_BASE = 'http://127.0.0.1:8000';
const DEMO_USER = 'kailash';

async function loginDemoUser() {
  try {
    const res = await fetch(API_BASE + '/auth/login', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({user_id: DEMO_USER})
    });
    if (!res.ok) {
      appendLog('Login failed: ' + res.status + ' ' + res.statusText);
      return false;
    }
    const j = await res.json();
    if (!j || !j.token) {
      appendLog('Login response missing token');
      return false;
    }
    token = j.token;
    appendLog('Logged in as demo user; token acquired.');
    return true;
  } catch (err) {
    appendLog('Login error: ' + err);
    alert('Unable to reach backend for login. Check server and try again.');
    return false;
  }
}

function appendLog(msg) {
  const now = new Date();
  const timeStr = now.toLocaleTimeString('en-US', { hour12: true, hour: '2-digit', minute: '2-digit', second: '2-digit' });
  let entry = `[${timeStr}] ${msg}`;
  
  if (logEl.textContent === 'No interactions yet.') logEl.textContent = '';
  logEl.textContent = entry + '\n' + logEl.textContent;
}

// Stop control state
let autoConfirmTimer = null;
let currentUtterance = null;
const stopBtn = document.getElementById('stop-btn');
const enrollBtn = document.getElementById('enroll-btn');

function speak(text) {
  // cancel any existing speech and speak the new text
  if (speechSynthesis.speaking || speechSynthesis.pending) {
    speechSynthesis.cancel();
  }
  const u = new SpeechSynthesisUtterance(text);
  currentUtterance = u;
  // Set voice to female
  const voices = speechSynthesis.getVoices();
  const femaleVoice = voices.find(v => v.name.includes('female') || v.name.includes('Female') || v.name.includes('woman') || v.name.includes('Woman'));
  if (femaleVoice) {
    u.voice = femaleVoice;
  }
  u.pitch = 1.2;
  u.rate = 0.9;
  micBtn.classList.add('speaking');
  if (stopBtn) stopBtn.classList.remove('hidden');
  u.onend = function() {
    currentUtterance = null;
    micBtn.classList.remove('speaking');
    if (stopBtn) stopBtn.classList.add('hidden');
    appendLog('🎙️ Speech ended');
  };
  u.onerror = function() {
    currentUtterance = null;
    micBtn.classList.remove('speaking');
    if (stopBtn) stopBtn.classList.add('hidden');
    appendLog('❌ Speech error');
  };
  speechSynthesis.speak(u);
}

function stopAssistant() {
  appendLog('Stopping assistant (user requested).');
  // stop recognition
  if (recognition) {
    try { recognition.stop(); } catch (e) {}
    recognition = null;
    micBtn.classList.remove('active');
    status.textContent = 'Idle';
  }
  // stop speech
  if (speechSynthesis.speaking || speechSynthesis.pending) {
    speechSynthesis.cancel();
  }
  // clear pending auto-confirm
  if (autoConfirmTimer) {
    clearTimeout(autoConfirmTimer);
    autoConfirmTimer = null;
    appendLog('Auto-confirm aborted.');
  }
  // update UI
  responseEl.textContent = 'Stopped by user.';
  if (stopBtn) stopBtn.classList.add('hidden');
}

async function sendTextToBackend(text, confirm_token=null) {
  if (autoConfirmTimer) { clearTimeout(autoConfirmTimer); autoConfirmTimer = null; }
  if (!token) {
    const ok = await loginDemoUser();
    if (!ok) return;
  }
  appendLog('Sending: ' + text);
  const payload = { user_id: DEMO_USER, text };
  if (confirm_token) payload.confirm_token = confirm_token;

  try {
    const res = await fetch(API_BASE + '/voice-assistant', {
      method: 'POST', headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token
      },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      let j = null;
      try { j = await res.json(); } catch (e) {}
      const detail = j && (j.detail || j.message) ? (j.detail || j.message) : res.statusText;
      appendLog('Backend error: ' + res.status + ' ' + detail);
      responseEl.textContent = 'Error: ' + detail;
      speak('Error: ' + detail);
      return;
    }

    const j = await res.json();
    appendLog('Backend response: ' + JSON.stringify(j));

    if (j.intent === 'unauthorized' || j.authorized === false) {
      appendLog(`❌ UNAUTHORIZED: Voice does not match. Score: ${j.verify_score ? j.verify_score.toFixed(3) : 'N/A'}`);
      responseEl.textContent = '🔒 ACCESS DENIED. Try again.';
      speak('Access denied. Try again.');
      return;
    }

    responseEl.textContent = (typeof j.response === 'string') ? j.response : JSON.stringify(j.response, null, 2);
    appendLog(`✅ Bot: ${j.response}`);
    speak(j.response);

    if (j.requires_confirmation) {
      appendLog('Confirmation required: id=' + j.confirmation_id);
      if (autoConfirmTimer) { clearTimeout(autoConfirmTimer); autoConfirmTimer = null; }
      autoConfirmTimer = setTimeout(() => {
        appendLog('Auto-confirming action...');
        autoConfirmTimer = null;
        sendTextToBackend('confirm:' + j.confirmation_id, j.confirmation_id);
      }, 2000);
    }
  } catch (err) {
    appendLog('Request failed: ' + err);
    responseEl.textContent = 'Request failed: ' + err;
    speak('Request failed.');
  }
}

// Examples buttons
document.addEventListener('click', e => {
  if (e.target && e.target.classList.contains('example-btn')) {
    const text = e.target.textContent.trim();
    transcriptEl.textContent = text;
    sendTextToBackend(text);
  }
});

micBtn.addEventListener('click', async () => {
  if (!token) {
    const ok = await loginDemoUser();
    if (!ok) return;
  }

  // Prefer getUserMedia + AudioContext recording for assistant (so we can verify speaker)
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    if (_isRecordingAssistant) {
      await stopAssistantRecordingAndSend();
    } else {
      await startAssistantRecording();
    }
    return;
  }

  // Fallback to Web Speech API if no getUserMedia
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    alert('Web Speech API is not supported in this browser. Use Chrome for best experience.');
    return;
  }

  const Syn = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (recognition) {
    // stop
    recognition.stop();
    recognition = null;
    micBtn.classList.remove('active');
    status.textContent = 'Idle';
    return;
  }

  recognition = new Syn();
  recognition.lang = 'en-US';
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.continuous = false;
  recognition.autoRestart = false;

  recognition.onstart = function() {
    micBtn.classList.add('active');
    micBtn.classList.add('listening');
    status.textContent = 'Listening...';
    appendLog('🎤 Listening for voice input...');
  };
  
  recognition.onend = function() {
    micBtn.classList.remove('active');
    micBtn.classList.remove('listening');
    status.textContent = 'Processing...';
    appendLog('✓ Speech detected - sending to server');
    recognition = null;
  };
  
  recognition.onerror = function(e) { 
    appendLog('❌ Error: ' + e.error); 
    status.textContent = 'Error';
    micBtn.classList.remove('active');
    micBtn.classList.remove('listening');
  };

  recognition.onresult = function(event) {
    let text = '';
    for (let i = event.resultIndex; i < event.results.length; i++) {
      text += event.results[i][0].transcript;
    }
    
    if (text.trim()) {
      transcriptEl.textContent = '🎤 You: ' + text;
      appendLog('Heard: ' + text);
      
      // Auto-send to server after speech ends
      setTimeout(() => {
        sendTextToBackend(text);
      }, 300);
    }
  };

  recognition.start();
});

// Stop button handler & keyboard shortcut
if (typeof stopBtn !== 'undefined' && stopBtn) {
  stopBtn.addEventListener('click', stopAssistant);
}
// Enroll (record) voice button
let _mediaStream = null;
let _audioCtx = null;
let _recorderNode = null;
let _recordingBuffers = [];
let _isRecordingEnroll = false;
let _isRecordingAssistant = false;

function _mergeBuffers(buffers, len) {
  const result = new Float32Array(len);
  let offset = 0;
  for (let i = 0; i < buffers.length; i++) {
    result.set(buffers[i], offset);
    offset += buffers[i].length;
  }
  return result;
}

function _floatTo16BitPCM(float32Array) {
  const l = float32Array.length;
  const buffer = new ArrayBuffer(l * 2);
  const view = new DataView(buffer);
  let offset = 0;
  for (let i = 0; i < l; i++, offset += 2) {
    let s = Math.max(-1, Math.min(1, float32Array[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
  }
  return view;
}

function _encodeWAV(samples, sampleRate) {
  const bytesPerSample = 2;
  const blockAlign = bytesPerSample * 1;
  const buffer = new ArrayBuffer(44 + samples.length * bytesPerSample);
  const view = new DataView(buffer);

  function writeString(view, offset, string) {
    for (let i = 0; i < string.length; i++) {
      view.setUint8(offset + i, string.charCodeAt(i));
    }
  }

  writeString(view, 0, 'RIFF');
  view.setUint32(4, 36 + samples.length * bytesPerSample, true);
  writeString(view, 8, 'WAVE');
  writeString(view, 12, 'fmt ');
  view.setUint32(16, 16, true); // subchunk1Size
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // channels
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * blockAlign, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, bytesPerSample * 8, true);
  writeString(view, 36, 'data');
  view.setUint32(40, samples.length * bytesPerSample, true);

  // write PCM samples
  const pcmView = _floatTo16BitPCM(samples);
  const pcmBytes = new Uint8Array(pcmView.buffer);
  const out = new Uint8Array(buffer);
  out.set(new Uint8Array(view.buffer, 0, 44), 0);
  out.set(pcmBytes, 44);
  return new Blob([out], { type: 'audio/wav' });
}

async function _blobToBase64(blob) {
  return await new Promise((resolve, reject) => {
    const fr = new FileReader();
    fr.onload = () => resolve(fr.result.split(',')[1]);
    fr.onerror = reject;
    fr.readAsDataURL(blob);
  });
}

async function startEnrollRecording() {
  try {
    _mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    _audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const src = _audioCtx.createMediaStreamSource(_mediaStream);
    _recorderNode = _audioCtx.createScriptProcessor(4096, 1, 1);
    _recordingBuffers = [];
    _recorderNode.onaudioprocess = (e) => {
      const ch = e.inputBuffer.getChannelData(0);
      _recordingBuffers.push(new Float32Array(ch));
    };
    src.connect(_recorderNode);
    _recorderNode.connect(_audioCtx.destination);
    _isRecordingEnroll = true;
    enrollBtn.textContent = 'Recording... (click to stop)';
    appendLog('Enrollment recording started');
  } catch (err) {
    appendLog('Could not start recording: ' + err);
    alert('Microphone access is required to enroll voice.');
  }
}

async function stopEnrollRecordingAndSend() {
  try {
    // stop nodes
    if (_recorderNode) {
      _recorderNode.disconnect();
      _recorderNode = null;
    }
    if (_audioCtx) {
      _audioCtx.close();
      _audioCtx = null;
    }
    if (_mediaStream) {
      _mediaStream.getTracks().forEach(t => t.stop());
      _mediaStream = null;
    }

    const length = _recordingBuffers.reduce((s, b) => s + b.length, 0);
    const merged = _mergeBuffers(_recordingBuffers, length);
    const sampleRate = (window.AudioContext && new (window.AudioContext)().sampleRate) || 44100;
    const wavBlob = _encodeWAV(merged, sampleRate);
    const b64 = await _blobToBase64(wavBlob);

    enrollBtn.textContent = 'Enroll Voice';
    appendLog('Enrollment recording complete, sending to server...');
    await sendEnrollToBackend(b64);
  } catch (err) {
    appendLog('Error finishing enrollment: ' + err);
    enrollBtn.textContent = 'Enroll Voice';
  } finally {
    _isRecordingEnroll = false;
  }
}

// Assistant recording (push-to-talk): similar to enroll but sends to /voice-assistant
async function startAssistantRecording() {
  try {
    _mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    _audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const src = _audioCtx.createMediaStreamSource(_mediaStream);
    _recorderNode = _audioCtx.createScriptProcessor(4096, 1, 1);
    _recordingBuffers = [];
    _recorderNode.onaudioprocess = (e) => {
      const ch = e.inputBuffer.getChannelData(0);
      _recordingBuffers.push(new Float32Array(ch));
    };
    src.connect(_recorderNode);
    _recorderNode.connect(_audioCtx.destination);
    _isRecordingAssistant = true;
    micBtn.classList.add('active');
    micBtn.classList.add('listening');
    status.textContent = 'Recording...';
    appendLog('🎤 Voice recording started... (click Stop to finish)');
  } catch (err) {
    appendLog('Could not start assistant recording: ' + err);
    alert('Microphone access is required for voice assistant.');
  }
}

async function stopAssistantRecordingAndSend() {
  try {
    // stop nodes
    if (_recorderNode) {
      _recorderNode.disconnect();
      _recorderNode = null;
    }
    if (_audioCtx) {
      _audioCtx.close();
      _audioCtx = null;
    }
    if (_mediaStream) {
      _mediaStream.getTracks().forEach(t => t.stop());
      _mediaStream = null;
    }

    micBtn.classList.remove('active');
    micBtn.classList.remove('listening');
    status.textContent = 'Idle';

    const length = _recordingBuffers.reduce((s, b) => s + b.length, 0);
    const merged = _mergeBuffers(_recordingBuffers, length);
    const sampleRate = (window.AudioContext && new (window.AudioContext)().sampleRate) || 44100;
    const wavBlob = _encodeWAV(merged, sampleRate);
    const b64 = await _blobToBase64(wavBlob);

    appendLog('Assistant recording complete, sending to server...');
    await sendAudioToAssistant(b64);
  } catch (err) {
    appendLog('Error finishing assistant recording: ' + err);
  } finally {
    _isRecordingAssistant = false;
  }
}

async function sendEnrollToBackend(audio_b64) {
  if (!token) {
    const ok = await loginDemoUser();
    if (!ok) return;
  }

  const payload = { user_id: DEMO_USER, audio_b64: 'data:audio/wav;base64,' + audio_b64 };
  try {
    const res = await fetch(API_BASE + '/voice-enroll', {
      method: 'POST', headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token
      },
      body: JSON.stringify(payload)
    });
    const j = await res.json();
    if (!res.ok) {
      appendLog('❌ Enroll failed: ' + res.status + ' ' + (j.detail || JSON.stringify(j)));
      alert('Enroll failed: ' + (j.detail || res.statusText));
      return;
    }
    appendLog('✅ Voice sample enrolled successfully');
  } catch (err) {
    appendLog('❌ Enroll request error: ' + err);
    alert('Enroll request failed: ' + err);
  }
}

// Send assistant audio to backend (/voice-assistant)
async function sendAudioToAssistant(audio_b64) {
  if (!token) {
    const ok = await loginDemoUser();
    if (!ok) return;
  }

  const payload = { user_id: DEMO_USER, audio_b64: 'data:audio/wav;base64,' + audio_b64 };
  try {
    const res = await fetch(API_BASE + '/voice-assistant', {
      method: 'POST', headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token
      },
      body: JSON.stringify(payload)
    });

    // if server returned non-OK, try to read JSON error
    if (!res.ok) {
      let j = null;
      try { j = await res.json(); } catch (e) {}
      const detail = j && (j.detail || j.message) ? (j.detail || j.message) : res.statusText;
      appendLog('Assistant error: ' + res.status + ' ' + detail);
      responseEl.textContent = 'Error: ' + detail;
      speak('Error: ' + detail);
      return;
    }

    const j = await res.json();
    appendLog('Assistant response: ' + JSON.stringify(j));

    // Handle unauthorized voice by server response
    if (j.intent === 'unauthorized' || j.authorized === false) {
      appendLog(`❌ UNAUTHORIZED: Voice does not match. Score: ${j.verify_score ? j.verify_score.toFixed(3) : 'N/A'}`);
      responseEl.textContent = '🔒 ACCESS DENIED. Try again.';
      speak('Access denied. Try again.');
      return;
    }

    responseEl.textContent = (typeof j.response === 'string') ? j.response : JSON.stringify(j.response, null, 2);
    speak(j.response);

    if (j.requires_confirmation) {
      appendLog('Confirmation required: id=' + j.confirmation_id);
      if (autoConfirmTimer) { clearTimeout(autoConfirmTimer); autoConfirmTimer = null; }
      autoConfirmTimer = setTimeout(() => {
        appendLog('Auto-confirming action...');
        autoConfirmTimer = null;
        sendTextToBackend('confirm:' + j.confirmation_id, j.confirmation_id);
      }, 2000);
    }
  } catch (err) {
    appendLog('Assistant request error: ' + err);
    responseEl.textContent = 'Request failed: ' + err;
    speak('Request failed.');
  }
}

if (typeof enrollBtn !== 'undefined' && enrollBtn) {
  enrollBtn.addEventListener('click', async () => {
    if (_isRecordingEnroll) {
      await stopEnrollRecordingAndSend();
    } else {
      await startEnrollRecording();
    }
  });
}

// Record button for multi-sample enrollment
const recordBtn = document.getElementById('record-btn');
let _multiSampleCount = 0;
let _isRecordingMulti = false;

if (typeof recordBtn !== 'undefined' && recordBtn) {
  recordBtn.addEventListener('click', async () => {
    if (_isRecordingMulti) {
      await stopMultiRecordingAndContinue();
    } else {
      _multiSampleCount = 0;
      await startMultiSampleEnrollment();
    }
  });
}

async function startMultiSampleEnrollment() {
  _multiSampleCount += 1;
  _isRecordingMulti = true;
  recordBtn.textContent = `Recording Sample ${_multiSampleCount}... (click to stop)`;
  recordBtn.style.background = '#e74c3c';
  appendLog(`🎤 Starting multi-sample enrollment (Sample ${_multiSampleCount}/3)...`);
  await startEnrollRecording();
}

async function stopMultiRecordingAndContinue() {
  try {
    if (_recorderNode) {
      _recorderNode.disconnect();
      _recorderNode = null;
    }
    if (_audioCtx) {
      _audioCtx.close();
      _audioCtx = null;
    }
    if (_mediaStream) {
      _mediaStream.getTracks().forEach(t => t.stop());
      _mediaStream = null;
    }

    const length = _recordingBuffers.reduce((s, b) => s + b.length, 0);
    const merged = _mergeBuffers(_recordingBuffers, length);
    const sampleRate = (window.AudioContext && new (window.AudioContext)().sampleRate) || 44100;
    const wavBlob = _encodeWAV(merged, sampleRate);
    const b64 = await _blobToBase64(wavBlob);

    appendLog(`✅ Sample ${_multiSampleCount} recorded. Sending to server...`);
    await sendEnrollToBackend(b64);

    if (_multiSampleCount < 3) {
      recordBtn.textContent = `Record Sample ${_multiSampleCount + 1}`;
      recordBtn.style.background = '';
      appendLog(`📍 Ready for sample ${_multiSampleCount + 1}. Click Record again.`);
    } else {
      recordBtn.textContent = 'Record (Multi-Sample)';
      recordBtn.style.background = '';
      appendLog(`🎉 All 3 samples enrolled! Voice authentication ready.`);
      _isRecordingMulti = false;
    }
  } catch (err) {
    appendLog('❌ Error in multi-sample enrollment: ' + err);
    recordBtn.textContent = 'Record (Multi-Sample)';
    recordBtn.style.background = '';
  }
}
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') stopAssistant();
});

// Pointermove parallax + card tilt (adds nice 3D effect)
if (!('ontouchstart' in window)) {
  document.documentElement.classList.add('has-pointermove');
  let lastRAF = 0;
  window.addEventListener('pointermove', (ev) => {
    const now = performance.now();
    if (now - lastRAF < 16) return; // throttle ~60fps
    lastRAF = now;
    const cx = window.innerWidth / 2;
    const cy = window.innerHeight / 2;
    const dx = (ev.clientX - cx) / cx; // -1 .. 1
    const dy = (ev.clientY - cy) / cy; // -1 .. 1

    document.querySelectorAll('.card[data-tilt]').forEach(el => {
      const ry = dx * 6; // rotateY
      const rx = -dy * 6; // rotateX
      el.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`;
    });

    document.querySelectorAll('.shape').forEach((s, i) => {
      const factor = 8 + i * 6;
      s.style.transform = `translate3d(${dx * factor}px, ${dy * factor}px, 0)`;
    });
  });

  window.addEventListener('pointerout', () => {
    document.querySelectorAll('.card[data-tilt]').forEach(el => { el.style.transform = ''; });
    document.querySelectorAll('.shape').forEach(s => { s.style.transform = ''; });
  });
}
