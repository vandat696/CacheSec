"""Theo dõi mục tiêu tích lũy. Giá trị mục tiêu và số tháng đều dương."""


def progress(saved, goal):
    return saved * 100 // goal


def per_month(needed, months):
    return needed // months
