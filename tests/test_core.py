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
