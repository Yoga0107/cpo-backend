ALL_DOMAINS = ("audit", "identity", "auth", "rbac", "plant", "module_registry", "user_management")


def resolve_enabled(spec: str) -> tuple[list[str], bool]:
    parts = [p.strip() for p in spec.split(",") if p.strip()]
    if parts == ["*"]:
        return list(ALL_DOMAINS), True
    unknown = set(parts) - set(ALL_DOMAINS) - {"integrations"}
    if unknown:
        raise ValueError(f"Unknown domains in CPO_ENABLED_DOMAINS: {sorted(unknown)}")
    return [d for d in ALL_DOMAINS if d in parts], "integrations" in parts
