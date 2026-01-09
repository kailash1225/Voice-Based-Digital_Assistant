"""
Auth helpers and a small token-based mock auth for demo.
- /auth/login -> returns a simple token that must be passed in Authorization header
- In production, replace with real identity provider (OAuth2/JWT)
"""
import secrets
from typing import Optional
import json
import os

TOKENS_FILE = "Backend/tokens.json"

def _load_tokens():
    """Load tokens from file"""
    if os.path.exists(TOKENS_FILE):
        try:
            with open(TOKENS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def _save_tokens(tokens):
    """Save tokens to file"""
    try:
        os.makedirs(os.path.dirname(TOKENS_FILE), exist_ok=True)
        with open(TOKENS_FILE, 'w') as f:
            json.dump(tokens, f)
    except:
        pass

TOKENS = _load_tokens()  # token -> user_id mapping (persisted)


def login(user_id: str) -> str:
    global TOKENS
    token = secrets.token_hex(16)
    TOKENS[token] = user_id
    _save_tokens(TOKENS)
    return token


def get_user_for_token(token: Optional[str]) -> Optional[str]:
    global TOKENS
    if not token:
        return None
    # Reload tokens in case they were updated elsewhere
    TOKENS = _load_tokens()
    return TOKENS.get(token)

