"""Executable Hard Rules: domain isolation, schema-per-domain, no cross-schema FKs."""
import ast
from pathlib import Path

from tests.conftest import BASES

APP = Path(__file__).resolve().parent.parent / "app"
EXEMPT = {APP / "main.py"}  # composition root mounts routers by name


def _violations(path: Path, own_domain: str | None) -> list[str]:
    out = []
    for node in ast.walk(ast.parse(path.read_text())):
        mods = []
        if isinstance(node, ast.ImportFrom) and node.module:
            mods.append((node.module, [a.name for a in node.names]))
        elif isinstance(node, ast.Import):
            mods += [(a.name, []) for a in node.names]
        for mod, names in mods:
            parts = mod.split(".")
            if parts[:2] != ["app", "domains"] or len(parts) < 3 or parts[2] == own_domain:
                continue
            ok = parts[3:4] == ["interface"] or (len(parts) == 3 and names == ["interface"])
            if not ok:
                out.append(f"{path.relative_to(APP)} imports {mod}")
    return out


def test_domains_only_import_other_domains_through_interface():
    bad = []
    for path in APP.rglob("*.py"):
        if path in EXEMPT:
            continue
        rel = path.relative_to(APP).parts
        own = rel[1] if rel[0] == "domains" and len(rel) > 2 else None
        bad += _violations(path, own)
    assert not bad, "\n".join(bad)


def test_core_does_not_depend_on_domains_or_integrations():
    for path in (APP / "core").rglob("*.py"):
        text = path.read_text()
        assert "app.domains" not in text and "app.integrations" not in text, path


def test_each_domain_has_its_own_schema_and_no_cross_schema_fks():
    schemas = [b.metadata.schema for b in BASES]
    assert len(set(schemas)) == len(schemas) and all(schemas)
    for base in BASES:
        for table in base.metadata.tables.values():
            for fk in table.foreign_keys:
                assert fk.column.table.schema == table.schema, f"{table.fullname} -> {fk.target_fullname}"


def test_every_domain_exposes_an_interface_module():
    for name in ("audit", "identity", "auth", "rbac"):
        assert (APP / "domains" / name / "interface.py").exists()
