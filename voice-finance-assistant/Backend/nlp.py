"""
NLP / Intent Engine (simple, rule-based for demo)
- recognize_intent(text) -> (intent, entities)
- Extracts simple entities: number (e.g., last 3 transactions), period (month), and keywords for bill, expense, etc.
"""
import re
from typing import Tuple, Dict

NUMBER_RE = re.compile(r"\b(last|last\s+)?(\d{1,3})\b")
AMOUNT_RE = re.compile(r"(\d+[,.]?\d*)\s*(?:rupee|rs|₹)?", re.I)
MONTH_RE = re.compile(r"(january|february|march|april|may|june|july|august|september|october|november|december)", re.I)


def recognize_intent(text: str) -> Tuple[str, Dict]:
    t = text.lower()
    entities = {}

    # number extraction for phrases like "last 3 transactions"
    m = re.search(r"last\s*(\d{1,3})\s*transactions", t)
    if m:
        entities['count'] = int(m.group(1))

    # generic number
    m2 = NUMBER_RE.search(t)
    if m2 and 'count' not in entities:
        try:
            entities['count'] = int(m2.group(2))
        except Exception:
            pass

    # month extraction
    m3 = MONTH_RE.search(t)
    if m3:
        entities['month'] = m3.group(1)

    # amounts
    m4 = AMOUNT_RE.search(t)
    if m4:
        try:
            entities['amount'] = float(m4.group(1).replace(',', ''))
        except Exception:
            pass

    # intents
    if 'balance' in t or 'how much' in t:
        return 'check_balance', entities
    if 'transaction' in t or 'recent' in t or 'last' in t:
        return 'recent_transactions', entities
    if 'spend' in t or 'spent' in t or 'expense' in t:
        return 'expense_summary', entities
    if 'bill' in t or 'due' in t:
        return 'bill_reminders', entities
    if 'transfer' in t or 'send' in t:
        # example sensitive action
        return 'transfer_funds', entities

    return 'unknown', entities
