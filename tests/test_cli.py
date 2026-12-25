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
