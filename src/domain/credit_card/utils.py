from src.schemas.credit_card import CreditCardAddRequest, CreditCardResponse
import re
from datetime import datetime, timezone

def map_credit_cards(cards: list) -> list[CreditCardResponse]:
    return [
        CreditCardResponse(
            id = str(card.id),
            user_id=card.user_id,
            card_holder_name=card.card_holder_name,
            card_number=card.card_number,
            exp_month=card.exp_month,
            exp_year=card.exp_year,
        )

        for card in cards
    ]



def is_valid_credit_card(data: CreditCardAddRequest) -> bool:
    card_number = re.sub(r"[ -]", "", data.card_number)

    # 1) digits only
    if not card_number.isdigit():
        return False

    # 2) length
    if not 13 <= len(card_number) <= 19:
        return False

    # 3) Luhn check
    if not _luhn_check(card_number):
        return False

     # 4) Expiry month check
    if not 1 <= data.exp_month <= 12:
        return False 

    # 5) Expiry date check (REAL-TIME)
    now = datetime.now(timezone.utc)

    # Cards expire at END of month → allow same month
    if data.exp_year < now.year:
        return False

    if data.exp_year == now.year and data.exp_month < now.month:
        return False

    # Optional: prevent unrealistic far future dates
    if data.exp_year > now.year + 20:
        return False

    # 5) CVV
    if not (data.cvv.isdigit() and len(data.cvv) in (3, 4)):
        return False

    return True


def _luhn_check(card_number: str) -> bool:
    total = 0
    reverse_digits = card_number[::-1]

    for i, digit in enumerate(reverse_digits):
        n = int(digit)

        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9

        total += n

    return total % 10 == 0