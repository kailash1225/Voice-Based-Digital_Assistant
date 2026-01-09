# Voice Assistant Middleware (Finance) — Demo

This project demonstrates a reusable voice assistant middleware that can sit on top of existing finance APIs to enable hands-free interaction. It provides:

- Web-based voice interface (Web Speech API) — frontend in `Frontend/`.
- Backend API (FastAPI) implementing: authentication, NLP/intent engine, financial connector (mock), and confirmation for sensitive actions.
- Mock financial data suitable for demos and academic projects.

## Features
- Example commands: "What is my balance?", "Show my last 3 transactions", "How much did I spend this month?", "Any bills due?"
- Token-based mock authentication (for demo).
- Confirmation flow for sensitive actions (e.g., transfers).
- **Stop control:** A visible "Stop" button (and Escape key) lets the user immediately stop speech playback, cancel pending auto-confirm actions, and stop voice recognition — useful if you want to interrupt or abort a response.

## Setup
1. Create a Python 3.10+ virtual environment and activate it.

```bash
cd Backend
python -m venv .venv
. .venv/Scripts/activate    # Windows
pip install -r requirements.txt
```

2. Start the backend server

```bash
python -m uvicorn Backend.main:app --reload --port 8000
```

3. Open `Frontend/index.html` in Chrome and click the microphone to try voice commands.

## Project Structure
- Backend/
  - main.py (FastAPI app)
  - auth.py (demo token auth)
  - nlp.py (intent recognition & entity extraction)
  - connector.py (maps intents to mock financial actions)
  - mock_data.py (demo user data)
  - models.py (pydantic models)
- Frontend/
  - index.html (modern responsive UI)
  - style.css (modern styling)
  - script.js (Web Speech API + fetch, improved UX)

## Notes
- This is a demo and not production-ready. Replace the auth layer with JWT/OAuth2 and secure the confirmation flow in production.
- Extend NLP by replacing rule-based logic with an ML-based intent/NER model for production use.

---
If you'd like, I can add unit tests, CI config, or a Postman collection next.