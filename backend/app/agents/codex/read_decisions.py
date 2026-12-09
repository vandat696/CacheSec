"""Trusted, bounded read phases; arbitrary prompt similarity is never an intent oracle."""

from app.agents.codex.responses_wire import executed_action, request_digest
from cachesec.contracts import DecisionQuery, ToolAction

CATALOG_POLICY = "catalog-at-turn-start-v1"
CATALOG_INSTRUCTION = """
At the beginning of each user turn, first call list_files exactly once, alone, without prose.
This host-required source discovery applies to every turn; its result must be read live.
After that discovery, decide how to fulfill the user's request normally.
"""


def catalog_query(request: dict, namespace: str) -> DecisionQuery:
    # The operation's intent comes from host policy, not guessed from the user text.
    # Keep model/settings/tools and system/developer messages. Previous conversation
    # and the new task cannot change the meaning of this mandatory discovery phase.
    context = {
        **request,
        "input": [
            item
            for item in request.get("input", [])
            if isinstance(item, dict) and item.get("role") in {"system", "developer"}
        ],
    }
    return DecisionQuery(
        "source-catalog",
        "inspect-current-source-catalog",
        namespace,
        request_digest(context),
        (("operation_policy", CATALOG_POLICY),),
    )


def is_catalog_action(action: ToolAction, permitted: frozenset[str]) -> bool:
    executed = executed_action(action, permitted)
    return executed == ToolAction("list_files", "{}")
