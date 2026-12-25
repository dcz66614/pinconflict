"""Parallel census collect with stage checkpoints (16 threads, <300 req/min)."""
import sys, json, hashlib, datetime, os
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, "src")
from pin_conflict import fetch
from pin_conflict.core import classify_edge, project_class

def batch_stage(path, ids, stage_file, chunk=100):
    if os.path.exists(stage_file):
        out = json.load(open(stage_file)); print(stage_file, "checkpoint", len(out), flush=True); return out
    ids = list(dict.fromkeys([i for i in ids if i]))
    chunks = [ids[i:i+chunk] for i in range(0, len(ids), chunk)]
    out = []
    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(fetch.get, path, {"ids": json.dumps(c)}) for c in chunks]
        for i, f in enumerate(as_completed(futs)):
            out.extend(f.result())
            if i % 25 == 0: print(stage_file, i, "/", len(chunks), flush=True)
    json.dump(out, open(stage_file, "w"))
    print(stage_file, "done", len(out), flush=True)
    return out

def main():
    formal = fetch.formal_game_versions()
    hits = [tuple(x) for x in json.load(open("data/census_hits.json"))]
    total = json.load(open("data/census_hits_meta.json"))["total_hits"]
    src_versions = {v["id"]: v for v in batch_stage("/versions", [h["latest_version"] for _, h in hits if h.get("latest_version")], "data/stage_src_versions.json")}
    pins = []
    for rank, h in hits:
        sv = src_versions.get(h.get("latest_version"))
        if not sv: continue
        for dep in sv.get("dependencies") or []:
            if dep.get("dependency_type") == "required" and dep.get("version_id"):
                pins.append((rank, h, sv, dep))
    print("pins", len(pins), flush=True)
    dep_versions = {v["id"]: v for v in batch_stage("/versions", [d["version_id"] for *_, d in pins], "data/stage_dep_versions.json")}
    projects = {p["id"]: p for p in batch_stage("/projects", [h["project_id"] for _, h in hits] + [d.get("project_id") for *_, d in pins], "data/stage_projects.json")}
    edges_by = {}
    for rank, h, sv, dep in pins:
        dv = dep_versions.get(dep["version_id"])
        if not dv: cls = {"class": "excluded_dep_version_missing"}
        else:
            dproj = projects.get(dep.get("project_id") or dv["project_id"], {})
            cls = classify_edge(sv, dv, formal, dproj.get("project_type", "unknown"))
        edges_by.setdefault(h["project_id"], []).append({
            "rank": rank, "source_project": h["project_id"], "source_slug": h["slug"],
            "source_team": projects.get(h["project_id"], {}).get("team"),
            "source_version": sv["id"], "source_version_number": sv.get("version_number"),
            "source_date": sv.get("date_published"), "source_downloads": h.get("downloads"),
            "dep_project": dep.get("project_id"), "dep_slug": projects.get(dep.get("project_id"), {}).get("slug"),
            "dep_team": projects.get(dep.get("project_id"), {}).get("team"),
            "dep_version": dep["version_id"], "dep_version_number": dv.get("version_number") if dv else None,
            "dep_date": dv.get("date_published") if dv else None, **cls})
    rows = []
    for rank, h in hits:
        sv = src_versions.get(h.get("latest_version")); edges = edges_by.get(h["project_id"], [])
        rows.append({"rank": rank, "project_id": h["project_id"], "slug": h["slug"],
            "downloads": h.get("downloads"), "team": projects.get(h["project_id"], {}).get("team"),
            "latest_version": h.get("latest_version"), "source_date": sv.get("date_published") if sv else None,
            "source_status": sv.get("status") if sv else None, "source_loaders": sv.get("loaders") if sv else None,
            "source_formal": sorted(set(sv.get("game_versions") or []) & set(formal)) if sv else [],
            "n_exact_required_pins": len(edges),
            "project_class": project_class([e["class"] for e in edges]) if sv else "fetch_missing",
            "edges": edges})
    out = "data/census_rows.jsonl"
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    meta = {"mode": "census", "total_hits": total, "n_projects": len(rows), "formal_game_versions": formal,
            "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "rows_sha256": hashlib.sha256(open(out, 'rb').read()).hexdigest()}
    json.dump(meta, open("data/census_meta.json", "w"), indent=1)
    from collections import Counter
    print(Counter(r["project_class"] for r in rows))
    print("edges", Counter(e["class"] for r in rows for e in r["edges"]))

if __name__ == "__main__":
    main()
