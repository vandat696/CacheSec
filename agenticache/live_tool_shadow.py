"""Session-local observation only: predictions never enter the model or executor."""

import threading
from collections import Counter

from agenticache.tool_prediction import ToolPredictor, ToolSequence, ToolStep


class LiveToolShadow:
    def __init__(self, emit):
        self.emit = emit
        self.lock = threading.RLock()
        self.training = []
        self.active = False
        self.serial = 0

    def begin(self):
        with self.lock:
            self.serial += 1
            self.active = True
            self.reason = None
            self.pending = set()
            self.history, self.rows = [], []
            self.predictor = ToolPredictor(tuple(self.training))
            self._predict()

    def _predict(self):
        self.prediction_id = f"{self.serial}:{len(self.history)}"
        self.predicted = self.predictor.predict("session", tuple(self.history))
        self.baseline = self.predictor.winner(self.predictor.frequency.get("session", Counter()))
        self.emit(
            "shadow_prediction",
            {
                "prediction_id": self.prediction_id,
                "predicted": self.predicted,
                "training_turns": len(self.training),
                "baseline": self.baseline,
                "mode": "shadow",
                "version": self.predictor.version,
            },
        )

    def invalidate(self, reason):
        with self.lock:
            if self.active:
                self.reason = self.reason or reason

    def requested(self, call_id, tool):
        with self.lock:
            if not self.active:
                return
            if self.pending:
                self.invalidate("parallel")
            self.pending.add(call_id)
            row = {
                "prediction_id": self.prediction_id,
                "call_id": call_id,
                "actual": tool,
                "predicted": self.predicted if not self.reason else None,
                "baseline": self.baseline if not self.reason else None,
            }
            row["matched"] = tool == row["predicted"] if row["predicted"] else None
            row["baseline_matched"] = tool == row["baseline"] if row["baseline"] else None
            self.rows.append(row)
            self.emit("shadow_match", {**row, "provisional": True})

    def completed(self, call_id, tool, outcome):
        with self.lock:
            if not self.active:
                return
            if call_id not in self.pending:
                self.invalidate("unpaired")
            self.pending.discard(call_id)
            self.history.append(ToolStep(tool, outcome))
            if not self.reason and not self.pending:
                # Prepared before the adapter sends this tool's response to Codex.
                self._predict()

    def finish(self, status):
        with self.lock:
            if not self.active:
                return
            if status != "completed" or self.pending:
                self.invalidate("incomplete")
            eligible = self.reason is None
            rows = self.rows if eligible else []
            self.emit(
                "shadow_summary",
                {
                    "turn": self.serial,
                    "eligible": eligible,
                    "reason": self.reason,
                    "observed": len(self.rows),
                    "evaluated": len(rows),
                    "predicted": sum(r["predicted"] is not None for r in rows),
                    "matched": sum(r["matched"] is True for r in rows),
                    "baseline_predicted": sum(r["baseline"] is not None for r in rows),
                    "baseline_matched": sum(r["baseline_matched"] is True for r in rows),
                    "training_turns": len(self.training),
                    "inference_bypassed": 0,
                },
            )
            if eligible and self.history:
                self.training.append(ToolSequence(str(self.serial), "session", tuple(self.history)))
                self.training = self.training[-100:]
            self.active = False
