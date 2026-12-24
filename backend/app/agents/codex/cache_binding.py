"""Trusted host fingerprints. Persisted candidates never replace current source/authority checks."""

import hashlib

from app.agents.codex.responses_wire import digest

POLICY = "codex-model-boundary-advice-v5"
TOP_K_MODES = ("1", "3", "5", "adaptive")
DEFAULT_TOP_K = "5"
EXACT_TTL_SECONDS = 86400


def local_policy(top_k=DEFAULT_TOP_K):
    if top_k not in TOP_K_MODES:
        raise ValueError("INVALID_ADVICE_TOP_K")
    return f"{POLICY}-strategies-v2.1-{top_k}"


def sharing_domain(setup, tools, model, cli_version, instructions, specifications):
    """Only anonymous workflow outcomes within one local authority and model."""
    if not getattr(tools, "local_project", False):
        return None
    repo = (
        tools.workspace.baseline["repository"]
        if getattr(tools, "sequence_workspace", False)
        else tools.repository
    )
    if not all(repo.get(key) for key in ("tenant_id", "repo_id", "authority_epoch")):
        return None
    if not setup.get("token") or not tools.config.get("control_authority") or not model:
        return None
    domain = digest(
        {
            "policy": local_policy(setup.get("advice_top_k", DEFAULT_TOP_K)),
            "tenant": repo["tenant_id"],
            "epoch": repo["authority_epoch"],
            "owner": setup.get("owner"),
            "credential": digest(setup["token"]),
            "config": tools.config,
            "model": model,
            "cli": cli_version,
            "instructions": instructions,
            "tools": specifications,
        }
    )
    return domain, digest([domain, repo["repo_id"]])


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
            "policy": local_policy(setup.get("advice_top_k", DEFAULT_TOP_K))
            if getattr(tools, "local_project", False)
            else POLICY,
            "entry_version": 1,
            "ttl_seconds": EXACT_TTL_SECONDS,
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
