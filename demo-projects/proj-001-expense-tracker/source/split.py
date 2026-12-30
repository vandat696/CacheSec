"""Chia tiền theo đầu người hoặc theo trọng số nguyên dương."""


def even(total, people):
    return [total // people] * people


def weighted(total, weights):
    return [total * w // sum(weights) for w in weights]
