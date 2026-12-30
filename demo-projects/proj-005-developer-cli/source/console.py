"""Trình bày trên terminal, độ rộng tính bằng số ký tự Python, luôn dương."""


def clip(text, width):
    return text[:width]


def numbered(lines):
    return [f"{i}. {line}" for i, line in enumerate(lines)]


def emit(lines, quiet):
    return [] if quiet else lines
