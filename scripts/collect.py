"""Collect pilot (dot offsets) or census top-N. Writes compact JSONL rows."""
import sys, json, hashlib, datetime
sys.path.insert(0, "src")
from pin_conflict import fetch
from pin_conflict.core import classify_edge, project_class

def collect(hits_with_rank, formal):
    src_ids = [h["latest_version"] for _, h in hits_with_rank if h.get("latest_version")]
    src_versions = {v["id"]: v for v in fetch.batch("/versions", src_ids)}
    # exact required pins
    pins = []  # (rank, hit, src_version, dep_entry)
    for rank, h in hits_with_rank:
        sv = src_versions.get(h.get("latest_version"))
        if not sv: continue
        for dep in sv.get("dependencies") or []:
            if dep.get("dependency_type") == "required" and dep.get("version_id"):
                pins.append((rank, h, sv, dep))
    dep_versions = {v["id"]: v for v in fetch.batch("/versions", [d["version_id"] for *_, d in pins])}
    proj_ids = [h["project_id"] for _, h in hits_with_rank] + [d.get("project_id") for *_, d in pins]
    projects = {p["id"]: p for p in fetch.batch("/projects", proj_ids)}
    rows = []
    edges_by_project = {}
    for rank, h, sv, dep in pins:
        dv = dep_versions.get(dep["version_id"])
        if not dv:
            cls = {"class": "excluded_dep_version_missing"}
        else:
            dproj = projects.get(dep.get("project_id") or dv["project_id"], {})
            cls = classify_edge(sv, dv, formal, dproj.get("project_type", "unknown"))
        edge = {
            "rank": rank, "source_project": h["project_id"], "source_slug": h["slug"],
            "source_team": projects.get(h["project_id"], {}).get("team"),
            "source_version": sv["id"], "source_version_number": sv.get("version_number"),
            "source_date": sv.get("date_published"), "source_downloads": h.get("downloads"),
            "dep_project": dep.get("project_id"), "dep_slug": projects.get(dep.get("project_id"), {}).get("slug"),
            "dep_team": projects.get(dep.get("project_id"), {}).get("team"),
            "dep_version": dep["version_id"],
            "dep_version_number": dv.get("version_number") if dv else None,
            "dep_date": dv.get("date_published") if dv else None,
            **cls,
        }
        edges_by_project.setdefault(h["project_id"], []).append(edge)
    for rank, h in hits_with_rank:
        sv = src_versions.get(h.get("latest_version"))
        edges = edges_by_project.get(h["project_id"], [])
        rows.append({
            "rank": rank, "project_id": h["project_id"], "slug": h["slug"],
            "downloads": h.get("downloads"), "team": projects.get(h["project_id"], {}).get("team"),
            "latest_version": h.get("latest_version"),
            "source_date": sv.get("date_published") if sv else None,
            "source_status": sv.get("status") if sv else None,
            "source_loaders": sv.get("loaders") if sv else None,
            "source_formal": sorted(set(sv.get("game_versions") or []) & set(formal)) if sv else [],
            "n_exact_required_pins": len(edges),
            "project_class": project_class([e["class"] for e in edges]) if sv else "fetch_missing",
            "edges": edges,
        })
    return rows

def main():
    mode = sys.argv[1]
    formal = fetch.formal_game_versions()
    if mode == "pilot":
        hits = []
        total = None
        for off in [0, 1000, 10000, 20000, 30000]:
            d = fetch.search_mods(off, 100); total = d["total_hits"]
            hits += [(off + i + 1, h) for i, h in enumerate(d["hits"])]
        out = "data/pilot_rows.jsonl"
    else:
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 15000
        hits = []; total = None
        for off in range(0, n, 100):
            d = fetch.search_mods(off, 100); total = d["total_hits"]
            hits += [(off + i + 1, h) for i, h in enumerate(d["hits"])]
            if off % 2000 == 0: print("search", off, flush=True)
        out = "data/census_rows.jsonl"
    rows = collect(hits, formal)
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    meta = {"mode": mode, "total_hits": total, "n_projects": len(rows),
            "formal_game_versions": formal, "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "rows_sha256": hashlib.sha256(open(out,'rb').read()).hexdigest()}
    json.dump(meta, open(out.replace("_rows.jsonl", "_meta.json"), "w"), indent=1)
    from collections import Counter
    print(meta["total_hits"], len(rows), Counter(r["project_class"] for r in rows))
    print("edges", Counter(e["class"] for r in rows for e in r["edges"]))

if __name__ == "__main__":
    main()
