# PinConflict

Audit whether a Modrinth mod's exact required dependency pins contradict
its declared Minecraft game versions.

Census (2026-12-25) of the 15,000 most-downloaded mods: 638 projects have
an eligible exact pin; 147 (23.04%) have a declaration conflict
(112 partial, 35 total). Recent (2025+) sources: 13.49% (58/430).
Declaration inconsistency only — no crash claim. See paper/paper.pdf and
RESULTS_SUMMARY.md; all numbers from results/summary.json.

## CLI
```
pip install .
pin-conflict indium        # exit 1: conflict_partial, missing 1.20.5/1.20.6
pin-conflict fabric-api    # exit 0: no eligible pin / no conflict
pin-conflict <slug> --json
```
Exit codes: 1 conflict, 0 no conflict or no eligible pin, 2 fetch failure
or not-a-mod/invalid input. The CLI checks the most recently published
listed version live by default; `--version-id <id>` checks a specific listed
version (the census used the search hit's `latest_version`). Duplicate pins
to the same dependency version are de-duplicated.

## Reproduce
```
python3 scripts/collect.py pilot          # pilot offsets
python3 scripts/collect_fast.py           # census (stage checkpoints in data/)
python3 scripts/analyze.py                # -> results/summary.json
python3 scripts/make_figures.py
python3 scripts/verify_all.py
python3 -m pytest tests/ -q
```
