"""
Financial API connector (mocked)
Provides a simple interface which maps intents to the mock financial backend.
"""
from typing import Dict, Any
from . import mock_data


def get_balance(user_id: str) -> str:
    user = mock_data.USERS.get(user_id)
    if not user:
        return "User not found"
    return f"Your balance is ₹{user['balance']}"


def get_transactions(user_id: str, count: int = 5) -> str:
    user = mock_data.USERS.get(user_id)
    if not user:
        return "User not found"
    tx = user.get('transactions', [])
    if not tx:
        return "No transactions found"
    
    tx_list = tx[:count]
    transactions_text = []
    for t in tx_list:
        amount_text = f"₹{t['amount']}" if t['amount'] > 0 else f"₹{abs(t['amount'])}"
        transaction = f"{t['desc']}: {amount_text}"
        transactions_text.append(transaction)
    
    return "Your recent transactions: " + ", ".join(transactions_text)


def get_expense_summary(user_id: str, period: str = 'month') -> str:
    # For demo, compute a simple sum of negative transactions in the list
    user = mock_data.USERS.get(user_id)
    if not user:
        return "User not found"
    total_spent = sum([abs(t['amount']) for t in user.get('transactions_detail', []) if t['type'] == 'debit'])
    return f"You spent ₹{total_spent} in the past {period}."


def get_bills(user_id: str) -> str:
    user = mock_data.USERS.get(user_id)
    if not user:
        return "User not found"
    bills = user.get('bills', [])
    if not bills:
        return "No bills found"
    
    bills_text = []
    for bill in bills:
        bill_text = f"{bill['name']} bill due is: ₹{bill['amount']} (Due: {bill['due_date']})"
        bills_text.append(bill_text)
    
    return " | ".join(bills_text)


def transfer_funds(user_id: str, amount: float, to_account: str) -> Dict[str, Any]:
    # Mock transfer: we will not change persistent state for a sandbox
    return {"status": "success", "message": f"Simulated transfer of ₹{amount} to {to_account}"}
