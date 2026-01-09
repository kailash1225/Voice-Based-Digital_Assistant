"""
Deprecated single-file finance engine kept for compatibility; prefer `Backend.connector` for richer behavior.
"""
from .connector import get_balance, get_transactions, get_expense_summary, get_bills


def process_financial_request(user_id: str, intent: str):
    if intent == 'check_balance':
        return get_balance(user_id)
    if intent == 'recent_transactions':
        return get_transactions(user_id)
    if intent == 'expense_summary':
        return get_expense_summary(user_id)
    if intent == 'bill_reminders':
        return get_bills(user_id)
    return "Sorry, I didn't understand that request."
