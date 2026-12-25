"""Regression: combined stale+fabric-api sensitivity must not filter the
denominator on the outcome (stale_only). Recomputed independently from
census rows and checked against results/summary.json."""
import json

rows=[json.loads(l) for l in open("data/census_rows.jsonl")]
meta=json.load(open("data/census_meta.json"))
s=json.load(open("results/summary.json"))
formal=sorted(meta["formal_game_versions"], key=lambda x: tuple(int(p) for p in x.split(".")), reverse=True)
age={g: len(formal)-i for i,g in enumerate(formal)}
def stale_only(e):
    return e["class"]=="conflict_partial" and max(age[g] for g in e["missing_formal"]) < min(age[g] for g in e["shared_formal"])
elig=[r for r in rows if r["project_class"] in ("eligible_no_conflict","conflict_partial","conflict_total")]

def combined(keep_denominator=False):
    keep=conf=0
    for r in elig:
        cs=[e for e in r["edges"] if e["class"].startswith(("eligible","conflict")) and e.get("dep_slug")!="fabric-api"]
        if cs or keep_denominator:
            keep+=1; conf+=any(e["class"].startswith("conflict") and not stale_only(e) for e in cs)
    return keep, conf

def test_combined_denominator_not_outcome_filtered():
    assert combined()==(536,58)
    assert combined(keep_denominator=True)==(638,58)
    sens=s["sensitivities"]
    assert sens["exclude_stale_and_fabric_api"]=={"eligible_projects":536,"conflict_projects":58,"pct":10.82}
    assert sens["exclude_stale_and_fabric_api_keep_denominator"]["pct"]==9.09

def test_no_withdrawn_first_loader():
    assert "by_first_common_loader" not in s
