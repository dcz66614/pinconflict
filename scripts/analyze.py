"""Analyze census rows -> results/summary.json (single source)."""
import json, math, random
from collections import Counter, defaultdict

rows = [json.loads(l) for l in open("data/census_rows.jsonl")]
meta = json.load(open("data/census_meta.json"))
pilot = [json.loads(l) for l in open("data/pilot_rows.jsonl")]
formal_newest_first = sorted(meta['formal_game_versions'], key=lambda x: tuple(int(p) for p in x.split('.')), reverse=True)
age_rank = {g: len(formal_newest_first) - i for i, g in enumerate(formal_newest_first)}  # larger=newer

def pct(k, n): return round(100.0 * k / n, 2) if n else None

eligible = [r for r in rows if r["project_class"] in ("eligible_no_conflict", "conflict_partial", "conflict_total")]
conflict = [r for r in eligible if r["project_class"].startswith("conflict")]
total_only = [r for r in eligible if r["project_class"] == "conflict_total"]
edges = [e for r in rows for e in r["edges"]]
elig_edges = [e for e in edges if e["class"].startswith(("eligible", "conflict"))]
conf_edges = [e for e in elig_edges if e["class"].startswith("conflict")]

def subgroup(pred):
    e = [r for r in eligible if pred(r)]; c = [r for r in e if r["project_class"].startswith("conflict")]
    return {"eligible": len(e), "conflict": len(c), "pct": pct(len(c), len(e))}

# stale-tag sensitivity: partial edge where all missing are older than all shared
def stale_only(e):
    if e["class"] != "conflict_partial": return False
    return max(age_rank[g] for g in e["missing_formal"]) < min(age_rank[g] for g in e["shared_formal"])
nonstale_conflict_projects = [r for r in eligible if any(
    e["class"] == "conflict_total" or (e["class"] == "conflict_partial" and not stale_only(e))
    for e in r["edges"])]
same_team = [e for e in elig_edges if e.get("source_team") and e["source_team"] == e.get("dep_team")]
diff_team_conflict = [r for r in eligible if any(
    e["class"].startswith("conflict") and not (e.get("source_team") and e["source_team"] == e.get("dep_team"))
    for e in r["edges"])]
p = len(conflict) / len(eligible) if eligible else 0

dep_counter = Counter(e["dep_slug"] for e in conf_edges)
summary = {
  "frame": {"total_hits": meta["total_hits"], "census_n": len(rows), "fetched_at_utc": meta["fetched_at_utc"],
            "rows_sha256": meta["rows_sha256"], "formal_game_versions_n": len(meta["formal_game_versions"])},
  "pilot": {"n": len(pilot), "exact_pins": sum(r["n_exact_required_pins"] for r in pilot),
            "eligible_projects": sum(1 for r in pilot if r["project_class"] != "no_eligible_pin"),
            "conflict_projects": sum(1 for r in pilot if r["project_class"].startswith("conflict"))},
  "composition_projects": dict(Counter(r["project_class"] for r in rows)),
  "headline": {"eligible_projects": len(eligible), "conflict_projects": len(conflict),
               "pct": pct(len(conflict), len(eligible)),
               "partial_projects": sum(1 for r in eligible if r["project_class"] == "conflict_partial"),
               "total_projects": len(total_only), "total_only_pct": pct(len(total_only), len(eligible)),
               "team_id_note": "Modrinth team ids are per-project here; author clustering used"},
  "edges": {"exact_pins": len(edges), "eligible": len(elig_edges), "conflict": len(conf_edges),
            "conflict_pct": pct(len(conf_edges), len(elig_edges)),
            "classes": dict(Counter(e["class"] for e in edges))},
  "recent_2025plus": subgroup(lambda r: (r["source_date"] or "") >= "2025-01-01"),
  "pre_2025": subgroup(lambda r: (r["source_date"] or "") < "2025-01-01"),
  "by_rank_band": {f"{lo}-{hi}": subgroup(lambda r, lo=lo, hi=hi: lo <= r["rank"] <= hi)
                   for lo, hi in [(1,100),(101,1000),(1001,5000),(5001,15000)]},
  "by_source_year": {y: subgroup(lambda r, y=y: (r["source_date"] or "")[:4] == y)
                     for y in sorted({(r["source_date"] or "")[:4] for r in eligible})},
  "sensitivities": {
    "total_only_pct": pct(len(total_only), len(eligible)),
    "exclude_stale_tag_partial": {"conflict_projects": len(nonstale_conflict_projects),
                                  "pct": pct(len(nonstale_conflict_projects), len(eligible)),
                                  "stale_only_edges": sum(1 for e in conf_edges if stale_only(e))},
    "exclude_same_team": {"conflict_projects": len(diff_team_conflict), "pct": pct(len(diff_team_conflict), len(eligible)),
                          "same_team_eligible_edges": len(same_team)},
    "downloads_weighted_pct": round(100 * sum(r["downloads"] or 0 for r in conflict) / max(1, sum(r["downloads"] or 0 for r in eligible)), 2),
  },
  "concentration": {"top_dep_projects_in_conflict_edges": dep_counter.most_common(10),
                    "conflict_source_projects": len(conflict)},
  "missing_count_distribution": dict(Counter(len(e.get("missing_formal") or []) for e in conf_edges)),
  "examples_conflict": [{"slug": r["slug"], "rank": r["rank"], "date": r["source_date"],
                         "edges": [{k: e.get(k) for k in ("dep_slug","dep_version_number","class","missing_formal","shared_formal","common_loaders")} for e in r["edges"] if e["class"].startswith("conflict")]}
                        for r in sorted(conflict, key=lambda r: r["rank"])[:15]],
}

# --- extra decomposition (author, loader, dep concentration) ---
src_versions = {v["id"]: v for v in json.load(open("data/stage_src_versions.json"))}
def author_of(r):
    v = src_versions.get(r["latest_version"]); return v.get("author_id") if v else None
auth_clusters = defaultdict(list)
for r in eligible: auth_clusters[author_of(r) or r["project_id"]].append(1 if r["project_class"].startswith("conflict") else 0)
auth_var = sum((sum(v)-len(v)*p)**2 for v in auth_clusters.values())/(len(eligible)**2)
summary["headline"]["author_clusters"] = len(auth_clusters)
summary["headline"]["author_cluster_se_pct"] = round(100*math.sqrt(auth_var),2)
summary["concentration"]["conflict_authors"] = len({author_of(r) for r in conflict})
summary["concentration"]["largest_author_conflict_projects"] = Counter(author_of(r) for r in conflict).most_common(1)[0][1]
def excl_dep(dep):
    keep=[]
    for r in eligible:
        cs=[e["class"] for e in r["edges"] if e.get("dep_slug")!=dep and e["class"].startswith(("eligible","conflict"))]
        if cs: keep.append(any(c.startswith("conflict") for c in cs))
    return {"eligible": len(keep), "conflict": sum(keep), "pct": pct(sum(keep), len(keep))}
summary["sensitivities"]["exclude_fabric_api_edges"] = excl_dep("fabric-api")
summary["recent_total_only"] = {"eligible": summary["recent_2025plus"]["eligible"],
  "total": sum(1 for r in eligible if r["project_class"]=="conflict_total" and (r["source_date"] or "")>="2025-01-01")}
summary["recent_total_only"]["pct"] = pct(summary["recent_total_only"]["total"], summary["recent_total_only"]["eligible"])

# audit sample selection (seed 9303): 60 eligible projects
rng = random.Random(9303)
audit = rng.sample(eligible, min(60, len(eligible)))
summary["audit_sample_slugs"] = [r["slug"] for r in audit]
try:
    notes = json.load(open("data/audit_notes.json"))
    summary["audit"] = {"n": len(notes), "agree": sum(1 for x in notes if x["agree"]),
                        "seed": 9303, "single_annotator": True,
                        "classes": dict(Counter(x["project_class"] for x in notes))}
except FileNotFoundError:
    summary["audit"] = None

# --- R2: frozen sensitivities + unit-explicit variants ---
def proj_rate(keep_edges):
    keep=[]; conf=0
    for r in eligible:
        cs=[e for e in r["edges"] if e["class"].startswith(("eligible","conflict")) and keep_edges(e)]
        if cs:
            keep.append(r); conf+=any(e["class"].startswith("conflict") for e in cs)
    return {"eligible_projects":len(keep),"conflict_projects":conf,"pct":pct(conf,len(keep))}
# one-edge-per-source (first eligible edge, stored order) - frozen in SPEC
first_conf=sum(1 for r in eligible if next(e for e in r["edges"] if e["class"].startswith(("eligible","conflict")))["class"].startswith("conflict"))
summary["sensitivities"]["one_edge_per_source_first"]={"eligible_projects":len(eligible),"conflict_projects":first_conf,"pct":pct(first_conf,len(eligible))}
# combined: fabric-api edges dropped (denominator 536); stale-only partials
# reclassified as non-conflict, NOT filtered out of the denominator
# (stale_only is an outcome property; filtering on it shrinks the denominator).
def combined_rate(keep_denominator=False):
    keep=[]; conf=0
    for r in eligible:
        cs=[e for e in r["edges"] if e["class"].startswith(("eligible","conflict")) and e.get("dep_slug")!="fabric-api"]
        if cs or keep_denominator:
            keep.append(r)
            conf+=any(e["class"].startswith("conflict") and not stale_only(e) for e in cs)
    return {"eligible_projects":len(keep),"conflict_projects":conf,"pct":pct(conf,len(keep))}
summary["sensitivities"]["exclude_stale_and_fabric_api"]=combined_rate()
summary["sensitivities"]["exclude_stale_and_fabric_api_keep_denominator"]=combined_rate(keep_denominator=True)
summary["sensitivities"]["exclude_fabric_api_keep_denominator"]={"eligible_projects":len(eligible),
  "conflict_projects":sum(1 for r in eligible if any(e["class"].startswith("conflict") and e.get("dep_slug")!="fabric-api" for e in r["edges"])),
  "pct":pct(sum(1 for r in eligible if any(e["class"].startswith("conflict") and e.get("dep_slug")!="fabric-api" for e in r["edges"])),len(eligible)),
  "note":"projects whose only eligible pin is fabric-api stay in denominator as non-conflict; contrast drop-denominator variant"}
summary["sensitivities"]["exclude_stale_tag_partial"]["eligible_projects"]=len(eligible)
summary["sensitivities"]["exclude_same_team"]["eligible_projects"]=len(eligible)
summary["sensitivities"]["exclude_same_team"]["note"]="vacuous: 0 same-team eligible edges (team ids are per-project); author clustering reported instead"
# loader units: any-common-loader (non-exclusive) + single-loader-only (exclusive)
loaders=sorted({ld for r in eligible for e in r["edges"] if e["class"].startswith(("eligible","conflict")) for ld in e["common_loaders"]})
summary["by_any_common_loader"]={ld:subgroup(lambda r,ld=ld:any(ld in e["common_loaders"] for e in r["edges"] if e["class"].startswith(("eligible","conflict")))) for ld in loaders}
summary["by_any_common_loader_note"]="non-exclusive project subgroups; eligible counts sum above 638"
def single_loader(r):
    ls={ld for e in r["edges"] if e["class"].startswith(("eligible","conflict")) for ld in e["common_loaders"]}
    return next(iter(ls)) if len(ls)==1 else None
summary["by_single_common_loader_only"]={ld:subgroup(lambda r,ld=ld:single_loader(r)==ld) for ld in loaders}
summary["multi_loader_projects"]=sum(1 for r in eligible if single_loader(r) is None)

json.dump(summary, open("results/summary.json", "w"), indent=1)
json.dump(audit, open("data/audit_sample.json", "w"), indent=1)
print(json.dumps(summary["headline"], indent=1)); print(summary["edges"]); print(summary["recent_2025plus"], summary["sensitivities"])
