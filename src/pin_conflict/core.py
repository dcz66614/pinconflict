"""Pure classification for Modrinth exact-pin declaration conflicts.

A conflict is a declaration inconsistency only: the source version declares
formal Minecraft release(s) that the exact required dependency version does
not declare, despite a shared loader. It does not prove the game crashes;
the dependency may work untagged, and another dependency version may fit.
"""
from __future__ import annotations

def formal_versions(version, formal):
    return sorted(set(version.get("game_versions") or []) & set(formal))

def classify_edge(source, dep, formal, dep_project_type="mod"):
    """Return dict with class in eligible/conflict variants or exclusion."""
    if source.get("status") != "listed" or dep.get("status") != "listed":
        return {"class": "excluded_unlisted"}
    if dep_project_type != "mod":
        return {"class": "excluded_dep_not_mod"}
    common_loaders = sorted(set(source.get("loaders") or []) & set(dep.get("loaders") or []))
    if not common_loaders:
        return {"class": "excluded_no_common_loader"}
    s_formal = formal_versions(source, formal)
    if not s_formal:
        return {"class": "excluded_no_formal_source_version"}
    d_formal = formal_versions(dep, formal)
    missing = [g for g in s_formal if g not in set(d_formal)]
    shared = [g for g in s_formal if g in set(d_formal)]
    if not missing:
        cls = "eligible_no_conflict"
    elif not shared:
        cls = "conflict_total"
    else:
        cls = "conflict_partial"
    return {"class": cls, "common_loaders": common_loaders,
            "source_formal": s_formal, "dep_formal": d_formal,
            "missing_formal": missing, "shared_formal": shared}

def project_class(edge_classes):
    eligible = [c for c in edge_classes if c.startswith("eligible") or c.startswith("conflict")]
    if not eligible:
        return "no_eligible_pin"
    if "conflict_total" in eligible:
        return "conflict_total"
    if "conflict_partial" in eligible:
        return "conflict_partial"
    return "eligible_no_conflict"
