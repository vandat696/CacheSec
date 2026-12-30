"""Chuẩn hóa mã phòng và mã phiếu in tại quầy."""


def room_code(text):
    return text.strip()


def ticket(number):
    return "BK-" + str(number)
