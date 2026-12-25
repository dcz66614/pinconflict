"""pin-conflict CLI: check a Modrinth mod's latest version exact pins."""
from __future__ import annotations
import argparse, json, sys
from . import fetch
from .core import classify_edge, project_class

def check(slug_or_id, version_id=None):
    if not slug_or_id or "/" in slug_or_id or slug_or_id.strip()!=slug_or_id:
        raise fetch.FetchError("invalid project slug/id")
    proj = fetch.get(f"/project/{slug_or_id}")
    if proj.get("project_type") != "mod":
        return {"project": proj.get("slug"), "class": "not_a_mod", "edges": []}
    versions = fetch.get(f"/project/{proj['id']}/version")
    listed = [v for v in versions if v.get("status") == "listed"]
    if not listed:
        raise fetch.FetchError("no listed versions")
    if version_id:
        source = next((v for v in listed if v.get("id")==version_id), None)
        if source is None:
            raise fetch.FetchError("version_id not a listed version of project")
    else:
        source = max(listed, key=lambda v: v.get("date_published") or "")
    formal = fetch.formal_game_versions()
    pins = list({d["version_id"]: d for d in source.get("dependencies") or []
            if d.get("dependency_type") == "required" and d.get("version_id")}.values())
    dep_versions = {v["id"]: v for v in fetch.batch("/versions", [d["version_id"] for d in pins])}
    dep_project_ids = [d.get("project_id") or dep_versions[d["version_id"]].get("project_id")
                       for d in pins if d["version_id"] in dep_versions]
    projects = {p["id"]: p for p in fetch.batch("/projects", dep_project_ids)}
    edges = []
    for d in pins:
        dv = dep_versions.get(d["version_id"])
        if not dv:
            edges.append({"dep_project": d.get("project_id"), "class": "excluded_dep_version_missing"})
            continue
        dproj = projects.get(d.get("project_id") or dv["project_id"])
        if not dproj:
            edges.append({"dep_project": dv.get("project_id"), "class": "excluded_dep_project_missing"})
            continue
        edges.append({"dep_slug": dproj.get("slug"), "dep_version_number": dv.get("version_number"),
                      **classify_edge(source, dv, formal, dproj.get("project_type", "unknown"))})
    return {"project": proj["slug"], "source_version_number": source.get("version_number"),
            "source_date": source.get("date_published"),
            "class": project_class([e["class"] for e in edges]), "edges": edges}

def main(argv=None):
    ap = argparse.ArgumentParser(prog="pin-conflict")
    ap.add_argument("project", help="Modrinth mod slug or project id")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--version-id", help="check this listed version id (census used search latest_version)")
    a = ap.parse_args(argv)
    try:
        r = check(a.project, a.version_id)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        print(f"{r['project']} {r.get('source_version_number','')} -> {r['class']}")
        for e in r["edges"]:
            print(f"  pin {e.get('dep_slug')} {e.get('dep_version_number','')}: {e['class']}"
                  + (f" missing={e['missing_formal']}" if e.get("missing_formal") else ""))
    return 2 if r["class"]=="not_a_mod" else 1 if r["class"].startswith("conflict") else 0

if __name__ == "__main__":
    sys.exit(main())
