"""Lập báo giá và dự tính tiền cọc tại quầy."""

from billing import charge, deposit, group_price
from calendar_view import confirmed
from occupancy import billed_minutes
from openings import starts
from refunds import fee, keep_deposit, payout
from reminders import remind_at


def quote(start, end, hourly, guests, notice):
    gross = charge(end - start, hourly)
    price = group_price(gross, guests)
    advance = deposit(price)
    return {
        "price": price,
        "deposit": advance,
        "cancel": {
            "return_deposit": advance - keep_deposit(advance, notice),
            "if_paid_in_full": payout(price, fee(price, notice)),
        },
    }


def shift(rows, room, start, end):
    local = [r for r in rows if r[1] == room]
    return {
        "confirmed": confirmed(local),
        "minutes": billed_minutes(local),
        "remind": remind_at(start, 30),
        "options": starts(480, 1080, end - start, 30),
    }
