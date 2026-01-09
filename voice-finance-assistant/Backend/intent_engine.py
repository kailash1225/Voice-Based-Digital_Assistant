def recognize_intent(text: str):
    text = text.lower()

    if "balance" in text:
        return "check_balance"
    elif "transaction" in text:
        return "recent_transactions"
    else:
        return "unknown"
