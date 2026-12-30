"""Danh sách chờ có thứ tự, số ghế khả dụng không âm."""


def enqueue(queue, guest):
    return queue + [guest]


def admit(groups, seats):
    return [g[0] for g in groups if g[1] <= seats]
