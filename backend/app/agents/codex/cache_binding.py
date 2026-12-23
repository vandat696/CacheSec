"""Trusted host fingerprints. Persisted candidates never replace current source/authority checks."""

import hashlib

from agenticache.experience.cache import DEFAULT_TTL_SECONDS
from app.agents.codex.responses_wire import digest

POLICY = "codex-model-boundary-advice-v5"
TTL_SECONDS = DEFAULT_TTL_SECONDS


def namespace(setup, tools, instructions, specifications, cli_version):
    snapshot = tools.snapshot
    if getattr(tools, "local_project", False):
        # A writable sequence's baseline profile binds its authorized source root;
        # generated files belong to mutable branch state, not a new cache namespace.
        profile = snapshot["source_profile_digest"]
        if getattr(tools, "sequence_workspace", False):
            profile = tools.workspace.baseline["snapshot"]["source_profile_digest"]
        snapshot = {
            "source_profile_digest": profile,
        }
    return digest(
        {
            "policy": POLICY,
            "entry_version": 1,
            "ttl_seconds": TTL_SECONDS,
            "cli": cli_version,
            "instructions": instructions,
            "credential": hashlib.sha256(setup["token"].encode()).hexdigest(),
            "repository": tools.repository,
            "snapshot": snapshot,
            "change_configuration": tools.config,
            "tools": specifications,
        }
    )


def dependencies(tools):
    staged = {
        path: hashlib.sha256(raw).hexdigest() for path, raw in getattr(tools, "staged", {}).items()
    }
    revision = getattr(tools, "revision", None)
    return digest(
        {
            "source": tools.snapshot.get("manifest_digest"),
            "profile": tools.snapshot.get("source_profile_digest"),
            "draft": staged,
            "revision": revision,
        }
    )
