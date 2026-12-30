"""Quyết định mã thoát và lịch thử lại. Không chạy lệnh hệ thống."""


def exit_code(runs):
    return int(any(s == "fail" for n, s, t in runs))


def delays(attempts, cap):
    return [2**i for i in range(attempts)]
