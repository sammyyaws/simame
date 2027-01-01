from decimal import ROUND_HALF_UP, Decimal

# ISO 4217 currencies whose smallest unit is not a hundredth.
DECIMALS = {"XOF": 0, "XAF": 0, "RWF": 0, "UGX": 0, "JPY": 0, "TND": 3, "KWD": 3}


def percentage_of(amount, rate):
    share = Decimal(amount) * Decimal(rate) / 100
    return int(share.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def format_money(amount, currency):
    digits = DECIMALS.get(currency, 2)
    return f"{currency} {Decimal(amount).scaleb(-digits):,.{digits}f}"
