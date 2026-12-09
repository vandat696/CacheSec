"""Trusted host fingerprints. Persisted candidates never replace current source/authority checks."""

import hashlib

from app.agents.codex.responses_wire import digest

POLICY = "codex-exact-read-v2-call-graph"
TTL_SECONDS = 86400


def namespace(setup, tools, instructions, specifications, cli_version):
    snapshot = tools.snapshot
    if getattr(tools, "local_project", False):
        # Snapshot/file UUIDs are UI handles; verified manifest/profile bind the physical source.
        snapshot = {
            "manifest_digest": snapshot["manifest_digest"],
            "source_profile_digest": snapshot["source_profile_digest"],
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
