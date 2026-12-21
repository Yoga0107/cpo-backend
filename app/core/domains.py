"""Which domains this process serves. Lets one codebase run as a monolith or as split services."""
ALL_DOMAINS = ("audit", "identity", "auth", "rbac", "module_registry")


def resolve_enabled(spec: str) -> tuple[list[str], bool]:
    """Return (enabled domains, integrations_enabled)."""
    parts = [p.strip() for p in spec.split(",") if p.strip()]
    if parts == ["*"]:
        return list(ALL_DOMAINS), True
    unknown = set(parts) - set(ALL_DOMAINS) - {"integrations"}
    if unknown:
        raise ValueError(f"Unknown domains in CPO_ENABLED_DOMAINS: {sorted(unknown)}")
    return [d for d in ALL_DOMAINS if d in parts], "integrations" in parts
