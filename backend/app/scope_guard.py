from __future__ import annotations

import json
from typing import List, Tuple
from urllib.parse import urlparse

from .config import ALLOWED_LOCAL_HOSTS, TESTCASES_DIR
from .models import Target


def load_scope_policy() -> dict:
    scope_file = TESTCASES_DIR / "scope.json"
    if scope_file.exists():
        return json.loads(scope_file.read_text(encoding="utf-8"))
    return {
        "allowed_hosts": list(ALLOWED_LOCAL_HOSTS),
        "is_authorized": True,
        "require_explicit_authorization": True,
    }


def validate_target_scope(
    target: Target,
    requested_categories: List[str] | None = None,
) -> Tuple[bool, str]:
    """Enforce ethical scope check before running any security tests."""
    policy = load_scope_policy()
    if not policy.get("is_authorized", True):
        return False, "Global scope policy disables testing in testcases/scope.json."

    if not target.is_authorized:
        return (
            False,
            f"Target '{target.name}' is NOT marked as authorized. "
            "ChatShield AI blocks runs without explicit authorization.",
        )

    parsed = urlparse(target.base_url)
    host = (parsed.hostname or "").lower()
    allowed_hosts = set(policy.get("allowed_hosts", list(ALLOWED_LOCAL_HOSTS)))
    if host not in allowed_hosts:
        return (
            False,
            f"Target host '{host}' is outside the authorized localhost scope ({sorted(allowed_hosts)}). "
            "External targets require explicit scope addition and written authorization.",
        )

    if requested_categories:
        allowed_cats = {c.strip() for c in target.allowed_test_types.split(",") if c.strip()}
        disallowed = [c for c in requested_categories if c not in allowed_cats]
        if disallowed:
            return (
                False,
                f"Requested test categories {disallowed} are outside the authorized scope for this target.",
            )

    return True, f"Scope verified: localhost target '{target.base_url}' is explicitly authorized."
