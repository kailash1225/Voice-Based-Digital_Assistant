/*
 * ML PREDICTION ENGINE - Frontend Integration Examples
 * Copy and adapt these snippets into your Frontend/script.js or React components
 */

// ============================================================================
// CONFIGURATION
// ============================================================================

const API_BASE_URL = "http://localhost:8000";
const PREDICTION_THRESHOLD = 0.5; // 0.3 = lenient, 0.5 = balanced, 0.75 = strict
let authToken = null;
let currentUser = null;

// ============================================================================
// SETUP: Get Auth Token
// ============================================================================

async function login(userId) {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: userId })
    });
    
    const data = await response.json();
    authToken = data.token;
    currentUser = userId;
    console.log("✅ Logged in as:", userId);
    return authToken;
  } catch (error) {
    console.error("❌ Login failed:", error);
  }
}

// ============================================================================
// STEP 1: ENROLL USER (First Time Setup)
// ============================================================================

async function enrollUserPattern(userId, sampleCommands) {
  /*
   * Call this during user registration/setup
   * 
   * Example sample commands:
   * [
   *   "what is my balance",
   *   "show recent transactions",
   *   "check my spending",
   *   "how much did I spend",
   *   "tell me my account balance"
   * ]
   */
  
  if (!authToken) {
    console.error("❌ Not logged in");
    return;
  }
  
  if (sampleCommands.length < 3) {
    console.error("❌ Need at least 3 sample commands");
    return;
  }
  
  try {
    const response = await fetch(`${API_BASE_URL}/prediction-enroll`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${authToken}`
      },
      body: JSON.stringify({
        user_id: userId,
        sample_commands: sampleCommands
      })
    });
    
    const data = await response.json();
    
    if (response.ok) {
      console.log("✅ User enrolled:", data);
      console.log(`   Samples stored: ${data.samples_stored}`);
      return {
        success: true,
        ...data
      };
    } else {
      console.error("❌ Enrollment failed:", data);
      return {
        success: false,
        error: data.detail || data.message
      };
    }
  } catch (error) {
    console.error("❌ Enrollment error:", error);
    return {
      success: false,
      error: error.message
    };
  }
}

// ============================================================================
// STEP 2: VERIFY COMMAND (Before Execution)
// ============================================================================

async function verifyUserCommand(userId, command, threshold = PREDICTION_THRESHOLD) {
  /*
   * Call this BEFORE executing any command
   * 
   * Returns:
   * {
   *   is_valid: boolean,
   *   confidence: number (0.0-1.0),
   *   reason: string,
   *   user_enrolled: boolean
   * }
   */
  
  if (!authToken) {
    console.error("❌ Not logged in");
    return null;
  }
  
  try {
    const response = await fetch(`${API_BASE_URL}/prediction-verify`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${authToken}`
      },
      body: JSON.stringify({
        user_id: userId,
        command: command,
        threshold: threshold
      })
    });
    
    const data = await response.json();
    
    if (response.ok) {
      console.log(`🔍 Prediction: ${data.is_valid ? "✅ VALID" : "❌ INVALID"}`);
      console.log(`   Confidence: ${(data.confidence * 100).toFixed(1)}%`);
      console.log(`   Reason: ${data.reason}`);
      return data;
    } else {
      console.error("❌ Verification error:", data);
      return null;
    }
  } catch (error) {
    console.error("❌ Verification error:", error);
    return null;
  }
}

// ============================================================================
// STEP 3: EXECUTE COMMAND WITH VERIFICATION
// ============================================================================

async function executeCommandWithVerification(userId, command) {
  /*
   * Safe command execution with verification
   * 
   * Flow:
   * 1. Verify prediction
   * 2. If valid, execute command
   * 3. If invalid, show warning
   */
  
  console.log(`\n🎤 Processing: "${command}"`);
  
  // Step 1: Verify
  const prediction = await verifyUserCommand(userId, command);
  
  if (!prediction) {
    console.error("❌ Prediction verification failed");
    showUIMessage("Verification failed. Please try again.", "error");
    return;
  }
  
  if (prediction.user_enrolled === false) {
    console.warn("⚠️ User not enrolled in prediction system");
    console.warn("   Skipping prediction check");
    // Proceed anyway (backward compatibility)
  }
  
  // Step 2: Check result
  if (prediction.is_valid) {
    console.log("✅ Command verified - executing...");
    showUIMessage(`✅ Command verified (${(prediction.confidence * 100).toFixed(0)}% confidence)`, "success");
    
    // Execute the actual command
    await executeVoiceCommand(userId, command);
  } else {
    console.error("❌ Command blocked - suspicious!");
    showUIMessage(
      `🛑 Command blocked: ${prediction.reason}\n` +
      `Confidence: ${(prediction.confidence * 100).toFixed(1)}%\n` +
      `Please contact support if this was legitimate.`,
      "error"
    );
    
    // Optional: Ask for confirmation
    askForManualConfirmation(userId, command);
  }
}

// ============================================================================
// STEP 4: USE ENHANCED VOICE ASSISTANT
// ============================================================================

async function processVoiceWithPrediction(userId, audioBase64, textTranscription = null) {
  /*
   * Full-featured voice processing with prediction
   * 
   * Handles:
   * - Voice verification
   * - Prediction verification
   * - Intent recognition
   * - Command execution
   */
  
  if (!authToken) {
    console.error("❌ Not logged in");
    return;
  }
  
  try {
    const response = await fetch(
      `${API_BASE_URL}/voice-assistant-with-prediction?threshold=${PREDICTION_THRESHOLD}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${authToken}`
        },
        body: JSON.stringify({
          user_id: userId,
          text: textTranscription || null,
          audio_b64: audioBase64,
          confirm_token: null
        })
      }
    );
    
    const data = await response.json();
    
    console.log("\n📊 Response:");
    console.log(`   Intent: ${data.intent}`);
    console.log(`   Authorized: ${data.authorized}`);
    console.log(`   Response: ${data.response}`);
    
    if (data.authorized) {
      showUIMessage(data.response, "success");
      speakText(data.response);
    } else {
      showUIMessage(
        `🛑 Access Denied: ${data.response}`,
        "error"
      );
    }
    
    return data;
  } catch (error) {
    console.error("❌ Error processing voice:", error);
    showUIMessage("Error processing request. Please try again.", "error");
  }
}

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================

function showUIMessage(message, type = "info") {
  /*
   * Display message in UI
   * Adapt to your UI framework (React, Vue, vanilla JS, etc.)
   */
  
  console.log(`[${type.toUpperCase()}] ${message}`);
  
  // Example for vanilla JS:
  const messageDiv = document.getElementById("message-display");
  if (messageDiv) {
    messageDiv.className = `message ${type}`;
    messageDiv.innerHTML = message;
    setTimeout(() => {
      messageDiv.innerHTML = "";
    }, 5000);
  }
}

function askForManualConfirmation(userId, command) {
  /*
   * Ask user to manually confirm suspicious command
   */
  
  const confirmed = confirm(
    `⚠️ Command verification failed.\n\n` +
    `Command: "${command}"\n\n` +
    `This command doesn't match your typical behavior.\n` +
    `Do you want to execute it anyway?`
  );
  
  if (confirmed) {
    console.log("👤 User confirmed - executing...");
    executeVoiceCommand(userId, command);
  } else {
    console.log("❌ User cancelled");
  }
}

async function executeVoiceCommand(userId, command) {
  /*
   * Execute the actual command via the voice assistant
   * Use the regular /voice-assistant endpoint
   */
  
  try {
    const response = await fetch(`${API_BASE_URL}/voice-assistant`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${authToken}`
      },
      body: JSON.stringify({
        user_id: userId,
        text: command,
        audio_b64: null
      })
    });
    
    const data = await response.json();
    console.log("✅ Command executed:", data.response);
    showUIMessage(data.response, "success");
    speakText(data.response);
    
    return data;
  } catch (error) {
    console.error("❌ Command execution failed:", error);
    showUIMessage("Failed to execute command", "error");
  }
}

function speakText(text) {
  /*
   * Use Web Speech API to speak the response
   */
  
  if (!("speechSynthesis" in window)) {
    console.warn("⚠️ Speech synthesis not supported");
    return;
  }
  
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 0.9;
  window.speechSynthesis.speak(utterance);
}

// ============================================================================
// USAGE EXAMPLES
// ============================================================================

/*

// EXAMPLE 1: User Registration (First Time)
async function setupNewUser() {
  // Step 1: Login
  await login("kailash");
  
  // Step 2: Collect sample commands from user
  const sampleCommands = [
    "what is my balance",
    "show recent transactions",
    "check my spending",
    "tell me my expenses",
    "how much did I spend"
  ];
  
  // Step 3: Enroll
  const enrollResult = await enrollUserPattern("kailash", sampleCommands);
  
  if (enrollResult.success) {
    console.log("✅ User ready for secure commands!");
  }
}

// EXAMPLE 2: Execute Command with Verification
async function userAsksForBalance() {
  await login("kailash");
  
  const command = "what is my balance";
  
  // Verify then execute
  await executeCommandWithVerification("kailash", command);
}

// EXAMPLE 3: Process Voice Command
async function handleVoiceInput(audioBase64) {
  await login("kailash");
  
  // Process with full verification
  await processVoiceWithPrediction("kailash", audioBase64);
}

// EXAMPLE 4: Manual Verification (For UI)
async function onUserSubmitCommand() {
  const userInput = document.getElementById("command-input").value;
  
  await login("kailash");
  
  // Verify before showing confirmation
  const result = await verifyUserCommand("kailash", userInput);
  
  if (result.is_valid) {
    console.log("✅ Safe to execute");
    // Show execute button
    document.getElementById("execute-button").disabled = false;
  } else {
    console.log("❌ Suspicious command");
    // Show warning
    document.getElementById("warning").style.display = "block";
  }
}

*/

// ============================================================================
// HTML UI EXAMPLE
// ============================================================================

/*

<!DOCTYPE html>
<html>
<head>
  <style>
    .message {
      padding: 10px;
      border-radius: 5px;
      margin: 10px 0;
    }
    .message.success {
      background: #d4edda;
      color: #155724;
      border: 1px solid #c3e6cb;
    }
    .message.error {
      background: #f8d7da;
      color: #721c24;
      border: 1px solid #f5c6cb;
    }
    .message.info {
      background: #d1ecf1;
      color: #0c5460;
      border: 1px solid #bee5eb;
    }
  </style>
</head>
<body>

<h1>🎤 Voice Finance Assistant with ML Prediction</h1>

<div id="message-display"></div>

<input id="command-input" type="text" placeholder="Enter command...">
<button onclick="verifyAndExecute()">Execute</button>

<script>
  async function verifyAndExecute() {
    const command = document.getElementById("command-input").value;
    await executeCommandWithVerification("kailash", command);
  }
</script>

</body>
</html>

*/
