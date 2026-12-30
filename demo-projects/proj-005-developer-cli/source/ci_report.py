"""Định dạng báo cáo từ dữ liệu có sẵn, không gọi shell."""

from console import emit, numbered
from filters import python_files, visible
from manifest import by_root
from options import quiet
from paths import basename, extension
from results import pass_percent
from timing import duration, slow


def inventory(files):
    names = visible([p for p, n in files])
    return {
        "python": [basename(p) for p in python_files(names)],
        "extensions": [extension(p) for p in names],
        "sizes": by_root(files),
    }


def feedback(runs, flags, threshold, failed):
    lines = ["INFO: " + duration(sum(t for n, s, t in runs))]
    lines.extend("ERROR: " + name for name in failed)
    return {
        "pass": pass_percent(runs),
        "slow": slow(runs, threshold),
        "lines": numbered(emit(lines, quiet(flags))),
    }
