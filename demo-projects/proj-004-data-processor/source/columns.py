"""Chọn và đổi tên trường với ánh xạ nguồn sang đích. Đích đổi tên không bị trùng."""


def rename(row, mapping):
    return {mapping[k]: v for k, v in row.items() if k in mapping}


def project(row, keys):
    return {k: row[k] for k in keys if k in row}
