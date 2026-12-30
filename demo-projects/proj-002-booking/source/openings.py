"""Các mốc mở cửa nhận phút nguyên. Thời lượng và bước luôn dương."""


def starts(begin, close, length, step):
    return list(range(begin, close - length, step))


def minutes_left(now, close):
    return close - now
