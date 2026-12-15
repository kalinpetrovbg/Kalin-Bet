from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def roll_reels() -> list[int]:
    import secrets

    return [secrets.randbelow(10) for _ in range(4)]  # 0..9


def compute_payout(reels: list[int], bet: Decimal) -> Decimal:
    """
    Payout table:
          4 times 7   → bet × 1000
          4 of a kind → bet × 100
          3 of a kind → bet × 4
          2 of a kind → bet × 1.75
    """
    if reels == [7, 7, 7, 7]:
        mult = Decimal("1000")
    else:
        max_cnt = Counter(reels).most_common(1)[0][1]
        if max_cnt == 4:
            mult = Decimal("100")
        elif max_cnt == 3:
            mult = Decimal("4")
        elif max_cnt == 2:
            mult = Decimal("1.65")
        else:
            mult = Decimal("0")
    return (bet * mult).quantize(Decimal("0.01"))
