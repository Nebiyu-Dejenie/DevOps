"""Fee of a transfer: 1 %, at least 5.00 and at most 100.00."""
import os, sys
from decimal import Decimal


def fee(amount):
    amount = Decimal(str(amount))
    if amount <= 0: raise ValueError("amount must be positive")
    return min(max(amount * Decimal(os.getenv("FEE_RATE", "0.01")), Decimal("5")), Decimal("100")).quantize(Decimal("0.01"))


if __name__ == "__main__": print(fee(sys.argv[1]))
