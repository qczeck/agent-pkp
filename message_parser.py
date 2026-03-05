import re

CATEGORIES = {"EIC", "EIP", "IC", "TLK", "KM", "KS", "KD", "KW", "REG", "R", "S", "PN"}


def parse_train_query(message: str) -> dict | None:
    """Parse train number from message like 'EIC 1400', 'IC5300', '1400'."""
    message = message.strip().upper()

    # Pattern: category + number (e.g. "EIC 1400", "IC5300")
    match = re.match(r"([A-Z]{1,3})\s*(\d{3,5})", message)
    if match:
        category = match.group(1)
        number = match.group(2)
        if category in CATEGORIES:
            return {"category": category, "number": number}

    # Pattern: just a number (e.g. "1400")
    match = re.match(r"(\d{3,5})$", message)
    if match:
        return {"category": None, "number": match.group(1)}

    return None
