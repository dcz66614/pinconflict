# Unit test report

```
..................                                                       [100%]
18 passed in 0.27s
```

## tests/test_core.py (verbatim)

```python
import sys; sys.path.insert(0, "src")
from pin_conflict.core import classify_edge, project_class

FORMAL = ["1.20", "1.20.1", "1.21", "1.21.1"]
def V(gv, loaders=["fabric"], status="listed"):
    return {"game_versions": gv, "loaders": loaders, "status": status}

def test_no_conflict():
    assert classify_edge(V(["1.21.1"]), V(["1.21.1", "1.21"]), FORMAL)["class"] == "eligible_no_conflict"
def test_partial():
    r = classify_edge(V(["1.20", "1.20.1"]), V(["1.20.1"]), FORMAL)
    assert r["class"] == "conflict_partial" and r["missing_formal"] == ["1.20"]
def test_total():
    assert classify_edge(V(["1.21.1"]), V(["1.20.1"]), FORMAL)["class"] == "conflict_total"
def test_snapshot_ignored():
    # non-formal source versions do not create conflicts
    assert classify_edge(V(["1.21.1", "24w14a"]), V(["1.21.1"]), FORMAL)["class"] == "eligible_no_conflict"
def test_no_common_loader():
    assert classify_edge(V(["1.21.1"], ["forge"]), V(["1.20.1"], ["fabric"]), FORMAL)["class"] == "excluded_no_common_loader"
def test_unlisted():
    assert classify_edge(V(["1.21.1"]), V(["1.20.1"], status="archived"), FORMAL)["class"] == "excluded_unlisted"
def test_dep_not_mod():
    assert classify_edge(V(["1.21.1"]), V(["1.20.1"]), FORMAL, "resourcepack")["class"] == "excluded_dep_not_mod"
def test_no_formal_source():
    assert classify_edge(V(["24w14a"]), V(["1.20.1"]), FORMAL)["class"] == "excluded_no_formal_source_version"
def test_missing_fields_fail_closed():
    assert classify_edge({}, {}, FORMAL)["class"] == "excluded_unlisted"
    assert classify_edge(V(None), V(None), FORMAL)["class"] == "excluded_no_formal_source_version"
def test_project_class_priority():
    assert project_class(["eligible_no_conflict", "conflict_partial"]) == "conflict_partial"
    assert project_class(["conflict_partial", "conflict_total"]) == "conflict_total"
    assert project_class(["excluded_unlisted"]) == "no_eligible_pin"
    assert project_class([]) == "no_eligible_pin"
```

## tests/test_cli.py (verbatim)

```python
import json, sys; sys.path.insert(0,"src")
from pin_conflict import cli, fetch

def fake(monkeypatch, dep_project_id="P2"):
    data={"/project/x":{"id":"P1","slug":"x","project_type":"mod"},
          "/project/P1/version":[{"id":"V2","status":"listed","date_published":"2026-01-02","version_number":"2","game_versions":["1.21.1"],"loaders":["fabric"],"dependencies":[{"dependency_type":"required","version_id":"D1","project_id":dep_project_id},{"dependency_type":"required","version_id":"D1","project_id":dep_project_id}]},
                                {"id":"V1","status":"listed","date_published":"2026-01-01","version_number":"1","game_versions":["1.21.1"],"loaders":["fabric"],"dependencies":[]}]}
    def batch(path, ids):
        if path=="/versions":
            return [{"id":"D1","project_id":"P2","status":"listed","version_number":"d","game_versions":["1.20.1"],"loaders":["fabric"]}]
        # mimic API: unknown/None ids return nothing
        return [{"id":"P2","slug":"dep","project_type":"mod"}] if "P2" in ids else []
    monkeypatch.setattr(cli.fetch, "get", lambda path,params=None: data[path])
    monkeypatch.setattr(cli.fetch, "batch", batch)
    monkeypatch.setattr(cli.fetch, "formal_game_versions", lambda: ["1.20.1","1.21.1"])

def test_cli_dedupes_and_conflicts(monkeypatch):
    fake(monkeypatch); r=cli.check("x"); assert r["class"]=="conflict_total" and len(r["edges"])==1

def test_cli_null_project_id_resolved_via_dep_version(monkeypatch):
    # dependency object omits project_id; must merge dv["project_id"] before /projects
    fake(monkeypatch, dep_project_id=None)
    r=cli.check("x"); assert r["class"]=="conflict_total" and r["edges"][0]["dep_slug"]=="dep"

def test_cli_version_id_selects_census_version(monkeypatch):
    fake(monkeypatch); r=cli.check("x","V1"); assert r["class"]=="no_eligible_pin"

def test_cli_invalid_slug():
    try: cli.check("a/b"); assert False
    except fetch.FetchError: pass

def test_cli_not_a_mod_exit2(monkeypatch):
    monkeypatch.setattr(cli.fetch, "get", lambda path,params=None: {"id":"P","slug":"x","project_type":"resourcepack"})
    assert cli.main(["x"])==2

def test_cli_json_output(monkeypatch, capsys):
    fake(monkeypatch); assert cli.main(["x","--json"])==1
    assert json.loads(capsys.readouterr().out)["class"]=="conflict_total"
```

## tests/test_analyze_sensitivities.py (verbatim)

```python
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
```

## scripts/verify_all.py (verbatim)

```python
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
```

## src/pin_conflict/fetch.py (verbatim)

```python
"""Modrinth API fetch with rate-limit respect (300/min documented header)."""
from __future__ import annotations
import json, time, urllib.parse, urllib.request, urllib.error

BASE = "https://api.modrinth.com/v2"
UA = "pin-conflict/0.1 (research; github dcz66614)"

class FetchError(RuntimeError):
    pass

def get(path, params=None, retries=3):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                remaining = r.headers.get("X-Ratelimit-Remaining")
                data = json.load(r)
            # stay well under limit
            time.sleep(0.22)
            if remaining is not None and int(remaining) < 20:
                time.sleep(5)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise FetchError("HTTP 429 rate limited; hard stop") from e
            if e.code == 404:
                raise FetchError(f"HTTP 404 {path}") from e
            if attempt == retries - 1:
                raise FetchError(f"HTTP {e.code} {path}") from e
            time.sleep(2 * (attempt + 1))
        except Exception as e:
            if attempt == retries - 1:
                raise FetchError(str(e)) from e
            time.sleep(2 * (attempt + 1))

def batch(path, ids, chunk=100):
    out = []
    ids = list(dict.fromkeys([i for i in ids if i]))
    for i in range(0, len(ids), chunk):
        out.extend(get(path, {"ids": json.dumps(ids[i:i+chunk])}))
    return out

def formal_game_versions():
    tags = get("/tag/game_version")
    return sorted([t["version"] for t in tags if t.get("version_type") == "release"])

def search_mods(offset, limit=100):
    facets = json.dumps([["project_type:mod"]])
    return get("/search", {"facets": facets, "limit": limit, "offset": offset, "index": "downloads"})
```
