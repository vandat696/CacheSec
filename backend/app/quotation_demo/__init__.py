"""Compatibility namespace for the quotation project; source lives outside the host."""

from pathlib import Path

__path__ = [
    str(Path(__file__).resolve().parents[3] / "demo-projects/quotation/source/app/quotation_demo")
]
