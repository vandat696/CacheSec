"""Opt-in synthetic observation CLI; the implementation belongs to the Codex adapter."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]


def main():
    from app.agents.codex.observation_demo.__main__ import main as observe

    return observe()


if __name__ == "__main__":
    raise SystemExit(main())
