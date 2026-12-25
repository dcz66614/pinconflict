"""Verify summary.json against census rows and documents."""
import json, re, sys
rows = [json.loads(l) for l in open("data/census_rows.jsonl")]
s = json.load(open("results/summary.json"))
ok = True
def check(name, cond):
    global ok
    print(("PASS" if cond else "FAIL"), name)
    ok = ok and cond
elig = [r for r in rows if r["project_class"] in ("eligible_no_conflict","conflict_partial","conflict_total")]
conf = [r for r in elig if r["project_class"].startswith("conflict")]
check("census n", len(rows) == s["frame"]["census_n"] == 15000)
check("eligible", len(elig) == s["headline"]["eligible_projects"])
check("conflict", len(conf) == s["headline"]["conflict_projects"])
check("headline pct", abs(100*len(conf)/len(elig) - s["headline"]["pct"]) < 0.011)
check("composition closes", sum(s["composition_projects"].values()) == len(rows))
check("edges close", sum(s["edges"]["classes"].values()) == s["edges"]["exact_pins"])
for doc in ["README.md", "RESULTS_SUMMARY.md", "paper/paper.tex"]:
    try: txt = open(doc).read()
    except FileNotFoundError: check(f"{doc} exists", False); continue
    check(f"{doc} headline pct", f"{s['headline']['pct']:.2f}" in txt)
    check(f"{doc} no unescaped % in tex" if doc.endswith(".tex") else f"{doc} eligible n",
          (not re.search(r"(?<!\\)%(?![0-9a-fA-F]{2})", txt.replace("\\%",""))) if doc.endswith(".tex")
          else str(s["headline"]["eligible_projects"]) in txt)
sens=s["sensitivities"]
check("one-edge sensitivity", sens["one_edge_per_source_first"]["eligible_projects"]==638)
check("combined sensitivity denominator", sens["exclude_stale_and_fabric_api"]=={"eligible_projects":536,"conflict_projects":58,"pct":10.82})
check("combined keep-denominator", sens["exclude_stale_and_fabric_api_keep_denominator"]=={"eligible_projects":638,"conflict_projects":58,"pct":9.09})
check("loader units", sum(v["eligible"] for v in s["by_single_common_loader_only"].values())+s["multi_loader_projects"]==638)
check("no deepwiki citation", "deepwiki" not in open("paper/paper.tex").read()+open("NOVELTY_REVIEW.md").read())
docs_all=open("paper/paper.tex").read()+open("RESULTS_SUMMARY.md").read()+open("README.md").read()
check("no withdrawn loader claim", "Fabric-first" not in docs_all and "35.42" not in docs_all and "by_first_common_loader" not in s)
check("no stale combined figure", "11.24" not in docs_all and "58/516" not in docs_all)
for row in ["536 & 58 & 10.82","638 & 58 & 9.09","536 & 78 & 14.55","638 & 137 & 21.47"]:
    check(f"table row {row}", row in open("paper/paper.tex").read())
print("ALL PASS" if ok else "FAILURES")
sys.exit(0 if ok else 1)
