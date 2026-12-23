"""Frozen, partitioned tool-transition baseline. Prediction is never authorization."""

from collections import Counter, defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class ToolStep:
    tool: str
    outcome: str


@dataclass(frozen=True)
class ToolSequence:
    source_id: str
    partition: str
    steps: tuple[ToolStep, ...]


class ToolPredictor:
    """Exact last-two-step matching; ties abstain. No learned execution policy."""

    version = "tool-transition-shadow-v1"

    def __init__(self, training: tuple[ToolSequence, ...]):
        self.sources = frozenset(sequence.source_id for sequence in training)
        self.transitions = defaultdict(Counter)
        self.frequency = defaultdict(Counter)
        for sequence in training:
            history = []
            for step in sequence.steps:
                key = (sequence.partition, tuple(history[-2:]))
                self.transitions[key][step.tool] += 1
                self.frequency[sequence.partition][step.tool] += 1
                history.append(step)

    @staticmethod
    def winner(counts):
        ordered = counts.most_common()
        if not ordered:
            return None
        if len(ordered) > 1 and ordered[0][1] == ordered[1][1]:
            return None
        return ordered[0][0]

    def predict(self, partition: str, history: tuple[ToolStep, ...]):
        return self.winner(self.transitions.get((partition, history[-2:]), Counter()))

    def evaluate(self, sequences: tuple[ToolSequence, ...]):
        if any(sequence.source_id in self.sources for sequence in sequences):
            raise ValueError("TRAIN_EVALUATION_OVERLAP")
        rows = []
        for sequence in sequences:
            history = []
            for index, step in enumerate(sequence.steps):
                # Compute prediction before exposing this step's tool or outcome.
                prediction = self.predict(sequence.partition, tuple(history))
                baseline = self.winner(self.frequency.get(sequence.partition, Counter()))
                rows.append(
                    {
                        "source_id": sequence.source_id,
                        "step": index,
                        "predicted": prediction,
                        "actual": step.tool,
                        "matched": prediction == step.tool if prediction else None,
                        "frequency_baseline": baseline,
                        "baseline_matched": baseline == step.tool if baseline else None,
                    }
                )
                history.append(step)
        predicted = sum(row["predicted"] is not None for row in rows)
        matched = sum(row["matched"] is True for row in rows)
        return {
            "version": self.version,
            "mode": "offline_shadow",
            "steps": len(rows),
            "predicted": predicted,
            "matched": matched,
            "coverage": predicted / len(rows) if rows else None,
            "agreement": matched / predicted if predicted else None,
            "inference_bypassed": 0,
            "token_savings": None,
            "rows": rows,
        }
