"""Lịch hiển thị theo phòng. Đầu ra là các mã đặt chỗ."""


def room_schedule(rows, room):
    return [r[0] for r in rows if r[1] == room]


def timeline(rows):
    return [r[0] for r in sorted(rows)]


def confirmed(rows):
    return [r[0] for r in rows if r[4] != "cancelled"]
