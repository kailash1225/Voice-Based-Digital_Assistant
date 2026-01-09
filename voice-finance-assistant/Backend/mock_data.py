"""
Mock financial data for demo and testing
"""
USERS = {
    "kailash": {
        "balance": 25000,
        "transactions": [
            {"id": "t1", "desc": "Amazon", "amount": -1200},
            {"id": "t2", "desc": "Swiggy", "amount": -450},
            {"id": "t3", "desc": "Salary", "amount": 50000},
            {"id": "t4", "desc": "Electricity Bill", "amount": -2300},
            {"id": "t5", "desc": "Grocery", "amount": -2200}
        ],
        "transactions_detail": [
            {"id": "t1", "type": "debit", "amount": 1200},
            {"id": "t2", "type": "debit", "amount": 450},
            {"id": "t3", "type": "credit", "amount": 50000}
        ],
        "bills": [
            {"name": "Electricity", "due_date": "2026-01-15", "amount": 2300},
            {"name": "Internet", "due_date": "2026-01-20", "amount": 999}
        ]
    }
}
