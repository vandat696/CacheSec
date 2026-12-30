"""Gợi ý nhãn từ nội dung và làm sạch tên nhóm."""


def match(note, mapping):
    return next((v for k, v in mapping.items() if k in note), None)


def clean_label(text):
    return text.strip()
