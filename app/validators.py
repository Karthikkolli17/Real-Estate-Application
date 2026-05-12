import re
from datetime import datetime


def is_valid_email(email):
    return bool(re.match(r"[^@]+@[^@]+\.[^@]+", email or ""))


def is_valid_card(card):
    return card.isdigit() and len(card) == 16


def is_valid_cvv(cvv):
    return cvv.isdigit() and len(cvv) == 3


def is_valid_expiry(expiry_str):
    try:
        exp_date = datetime.strptime(expiry_str, "%Y-%m-%d")
        return exp_date > datetime.now()
    except (ValueError, TypeError):
        return False
